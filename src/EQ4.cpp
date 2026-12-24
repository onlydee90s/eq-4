// EQ4.cpp - EQ-4: simple, readable 4-band parametric EQ for MPC standalone
// (comic pop-art MAG edition, sibling of EQ-8 and MAG).
//
// SPDX-License-Identifier: MIT
//
// Low-Shelf + 2x Mid Bell + High-Shelf, plus a 24 dB/oct HPF (two cascaded
// Butterworth biquads). Minimum-phase RBJ biquads: zero latency, no
// lookahead, tiny CPU. Touch-first UI: MAIN page with band map, one page
// per band with a big XY pad (drag node: X = Freq, Y = Gain) and large
// Gain / Freq / Q knobs; Q-Links per band page.
//
// Parameter layout (permanent once released - append only):
//   0 Output, 1 Bypass, 2 HPF On, 3 HPF Freq,
//   per band b (1..4): On, Freq, Gain, Q   (base 4, stride 4)
//   20 Preset
// Parameter 0 is Output: the host nudges it on every load, harmlessly.
//
// Realtime notes: no allocation/locks/IO in process(). Parameters smoothed
// (log-domain Freq/Q), coefficients recomputed once per block only where
// values moved. NaN/Inf sanitised; state reset if output goes non-finite.

#include "mpc_plugin.h"
#include "dsp/math.h"
#include "dsp/biquad.h"
#include "dsp/smoother.h"

#include <atomic>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace mpc::dsp;

class EQ4 : public mpc::Plugin
{
public:
    static constexpr int kOutput = 0;
    static constexpr int kBypass = 1;
    static constexpr int kHpfOn = 2;
    static constexpr int kHpfFreq = 3;
    static constexpr int kBandBase = 4;
    static constexpr int kPerBand = 4;
    static constexpr int kNumBands = 4;
    static constexpr int kPreset = kBandBase + kNumBands * kPerBand;  // 20
    static constexpr int kNumParams = kPreset + 1;                    // 21

    static constexpr int bandParam(int band, int which)
    { return kBandBase + band * kPerBand + which; }
    enum BandParam { kOn = 0, kFreq = 1, kGain = 2, kQ = 3 };
    struct Preset { const char* name; float v[kPreset]; };
    // Fixed band types: 0 Low-Shelf, 1/2 Bell, 3 High-Shelf.

    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "EQ-4";
        i.vendor = "Underdog";
        i.uniqueId = MPC_FOURCC('D', 'E', 'Q', '4');  // == "uid" in plugin.json
        i.version = 1109;
        i.isInstrument = false;
        i.numInputs = 2;
        i.numOutputs = 2;
        i.tailSamples = 0;
        return i;
    }

    EQ4() : mpc::Plugin(makeInfo())
    {
        using namespace mpc;
        addParam(floatParam("output", "Output", -24.0f, 24.0f, 0.0f, "dB", 1));
        addParam(boolParam("bypass", "Bypass", false));
        addParam(boolParam("hpf_on", "HPF On", true));
        addParam(logParam("hpf_freq", "HPF Freq", 20.0f, 1000.0f, 30.0f, "Hz", 0));

        struct BandDef { const char* id; const char* name; float freq; float q; };
        static const BandDef kBands[kNumBands] = {
            {"low",  "Low",  100.0f,  0.71f},   // Low-Shelf, red
            {"mid1", "Mid1", 500.0f,  1.0f},    // Bell, yellow
            {"mid2", "Mid2", 2500.0f, 1.0f},    // Bell, teal
            {"high", "High", 8000.0f, 0.71f},   // High-Shelf, magenta
        };
        for (int b = 0; b < kNumBands; ++b)
        {
            char buf[32];
            auto makeId = [&](const char* suffix) {
                std::snprintf(buf, sizeof(buf), "%s_%s", kBands[b].id, suffix);
                return std::string(buf);
            };
            auto makeName = [&](const char* suffix) {
                std::snprintf(buf, sizeof(buf), "%s %s", kBands[b].name, suffix);
                return std::string(buf);
            };
            addParam(boolParam(makeId("on").c_str(), makeName("On").c_str(), true));
            addParam(logParam(makeId("freq").c_str(), makeName("Freq").c_str(),
                              20.0f, 20000.0f, kBands[b].freq, "Hz", 0));
            addParam(floatParam(makeId("gain").c_str(), makeName("Gain").c_str(),
                                -15.0f, 15.0f, 0.0f, "dB", 1));
            addParam(logParam(makeId("q").c_str(), makeName("Q").c_str(),
                              0.1f, 18.0f, kBands[b].q, "", 2));
        }

        // Presets: plain-unit values for params 0..19 (Preset itself appended).
        // Order: Out, Bypass, HPF On, HPF Freq,
        //        Low(On,F,G,Q), Mid1, Mid2, High
        static const Preset kPresets[] = {
            {"Flat",
             {0,0, 1,30, 1,100,0,0.71f, 1,500,0,1, 1,2500,0,1, 1,8000,0,0.71f}},
            {"Vocal",
             {0,0, 1,90, 1,120,-2,0.71f, 1,350,-2.5f,1, 1,3200,3,0.9f, 1,10000,2.5f,0.71f}},
            {"Drum Bus",
             {-2,0, 1,35, 1,90,4,0.8f, 1,400,-2,1, 1,3000,2.5f,1, 1,9000,3,0.71f}},
            {"Bass Clean",
             {0,0, 1,45, 1,80,2,0.71f, 1,250,-3,1.2f, 1,2000,0,1, 1,8000,0,0.71f}},
            {"Air",
             {-1,0, 1,30, 1,100,0,0.71f, 1,500,-1,1, 1,4000,1.5f,0.9f, 1,12000,4,0.71f}},
            {"Comic POW",
             {-3,0, 1,40, 1,85,4.5f,0.9f, 1,300,3,1.2f, 1,2500,-2,1.4f, 1,9000,4,0.8f}},
        };
        static constexpr int kNumPresets = (int)(sizeof(kPresets) / sizeof(kPresets[0]));
        presets_.assign(kPresets, kPresets + kNumPresets);

        std::vector<std::string> names;
        for (const auto& p : presets_) names.push_back(p.name);
        addParam(choiceParam("preset", "Preset", names, 0));

        for (int i = 0; i < kNumPresets; ++i)
        {
            std::vector<float> v(presets_[(size_t)i].v, presets_[(size_t)i].v + kPreset);
            v.push_back((float)i);
            addProgram(presets_[(size_t)i].name, std::move(v));
        }
        if (numParams() != kNumParams) mpc::log("EQ4: parameter count mismatch");
    }

    void prepare(double sampleRate, int /*maxBlockSize*/) override
    {
        sr_ = sampleRate;
        for (auto& band : bands_)
        {
            band.logFreq.setTime(15.0f, sampleRate);
            band.gain.setTime(15.0f, sampleRate);
            band.logQ.setTime(15.0f, sampleRate);
            band.dirty = true;
        }
        hpfLogFreq_.setTime(15.0f, sampleRate);
        outGain_.setTime(15.0f, sampleRate);
        snapAll();
    }

    void reset() override
    {
        // reset() runs after state/program loads: a preset value that
        // arrived as part of a load must not overwrite the loaded knobs.
        pendingPreset_.store(-1, std::memory_order_relaxed);
        for (auto& band : bands_) { band.filter.reset(); band.dirty = true; }
        hpf1_.reset(); hpf2_.reset(); hpfDirty_ = true;
        snapAll();
    }

    // Preset chosen in the banner applies on the next process() block
    // (deferred, same pattern as MAG, so loads don't clobber knob values).
    //
    // Host screen sync: the MPC keeps its own parameter model for the
    // screen/skin and refreshes it from audioMasterAutomate
    // (notifyHostParameterChanged). A preset chosen in the host's top
    // bar arrives as setProgram(), which sets every parameter through
    // set() WITHOUT notifying the host; reset() (stateLoadPending)
    // then clears pendingPreset_ before process(), so
    // applyPendingPreset() never runs for a top-bar change and the
    // knobs on screen kept the old preset's values. setProgram() sets
    // Preset last, after every knob value, so here all parameters
    // already hold the new preset: push them all to the host model
    // now. For a banner tap the knob values are still the old ones at
    // this point; applyPendingPreset() notifies again with the new
    // values on the next block. syncHostAfterProgramChange() in
    // process() covers any other host path that changes the program.
    void parameterChanged(int index, float plainValue) override
    {
        if (index != kPreset) return;
        if (notifyingHost_.load(std::memory_order_relaxed)) return;  // host echo of our own automate
        const int preset = (int)plainValue;
        if (preset >= 0 && preset < (int)presets_.size())
        {
            pendingPreset_.store(preset, std::memory_order_relaxed);
            notifyAllParametersToHost();
        }
    }

    void process(mpc::ProcessContext& ctx) override
    {
        syncHostAfterProgramChange();
        applyPendingPreset();
        const double sr = ctx.sampleRate > 0.0 ? ctx.sampleRate : sr_;
        const float* inL = ctx.inputs[0];
        const float* inR = ctx.numInputs > 1 ? ctx.inputs[1] : ctx.inputs[0];
        float* outL = ctx.outputs[0];
        float* outR = ctx.numOutputs > 1 ? ctx.outputs[1] : ctx.outputs[0];

        if (getBool(kBypass))
        {
            for (int i = 0; i < ctx.numFrames; ++i)
            { outL[i] = sanitize(inL[i]); outR[i] = sanitize(inR[i]); }
            return;
        }

        outGain_.setTarget(dbToGain(clamp(get(kOutput), -24.0f, 24.0f)));
        const float outG = advance(outGain_, ctx.numFrames);

        // HPF: 24 dB/oct Butterworth (Q 0.541 / 1.307), freq smoothed.
        const bool hpfOn = getBool(kHpfOn);
        hpfLogFreq_.setTarget(std::log(clamp(get(kHpfFreq), 20.0f, 1000.0f)));
        const float hpfFreq = std::exp(advance(hpfLogFreq_, ctx.numFrames));
        if (!hpfOn && hpfWasOn_) { hpf1_.reset(); hpf2_.reset(); hpfWasOn_ = false; }
        if (hpfOn && (!hpfWasOn_ || hpfDirty_ ||
                      std::fabs(hpfFreq - hpfLastFreq_) > 0.001f * hpfLastFreq_))
        {
            const float f = clamp(hpfFreq, 10.0f, 0.45f * (float)sr);
            hpf1_.setCoeffs(BiquadCoeffs::highpass(sr, f, 0.5412f));
            hpf2_.setCoeffs(BiquadCoeffs::highpass(sr, f, 1.3066f));
            hpfLastFreq_ = hpfFreq; hpfDirty_ = false; hpfWasOn_ = true;
        }

        for (int b = 0; b < kNumBands; ++b)
        {
            Band& band = bands_[b];
            const bool on = getBool(bandParam(b, kOn));
            const float freq = clamp(get(bandParam(b, kFreq)), 20.0f, 20000.0f);
            const float gain = clamp(get(bandParam(b, kGain)), -15.0f, 15.0f);
            const float q = clamp(get(bandParam(b, kQ)), 0.1f, 18.0f);

            band.logFreq.setTarget(std::log(freq));
            band.gain.setTarget(gain);
            band.logQ.setTarget(std::log(q));
            const float sFreq = std::exp(advance(band.logFreq, ctx.numFrames));
            const float sGain = advance(band.gain, ctx.numFrames);
            const float sQ = std::exp(advance(band.logQ, ctx.numFrames));

            if (!on)
            {
                if (band.wasOn) { band.filter.reset(); band.wasOn = false; }
                continue;
            }
            if (!band.wasOn) { band.wasOn = true; band.dirty = true; }

            if (band.dirty ||
                std::fabs(sFreq - band.lastFreq) > 0.001f * band.lastFreq ||
                std::fabs(sGain - band.lastGain) > 0.001f ||
                std::fabs(sQ - band.lastQ) > 0.001f * band.lastQ)
            {
                band.filter.setCoeffs(makeCoeffs(sr, b, sFreq, sQ, sGain));
                band.lastFreq = sFreq; band.lastGain = sGain; band.lastQ = sQ;
                band.dirty = false;
            }
        }

        for (int i = 0; i < ctx.numFrames; ++i)
        {
            float l = sanitize(inL[i]);
            float r = sanitize(inR[i]);
            if (hpfWasOn_) { hpf1_.process(l, r); hpf2_.process(l, r); }
            for (int b = 0; b < kNumBands; ++b)
                if (bands_[b].wasOn) bands_[b].filter.process(l, r);
            outL[i] = sanitize(l) * outG;
            outR[i] = sanitize(r) * outG;
        }

        if (ctx.numFrames > 0 &&
            (!std::isfinite(outL[ctx.numFrames - 1]) || !std::isfinite(outR[ctx.numFrames - 1])))
        {
            for (auto& band : bands_) { band.filter.reset(); band.dirty = true; }
            hpf1_.reset(); hpf2_.reset(); hpfDirty_ = true;
        }
    }

private:
    struct Band
    {
        StereoBiquad filter;
        Smoother logFreq, gain, logQ;
        bool wasOn = false;
        bool dirty = true;
        float lastFreq = 0.0f, lastGain = 0.0f, lastQ = 0.0f;
    };
    static float sanitize(float x) { return std::isfinite(x) ? x : 0.0f; }

    static float advance(Smoother& s, int frames)
    {
        const int steps = frames < 64 ? frames : 64;
        float v = s.value();
        for (int i = 0; i < steps; ++i) v = s.process();
        return v;
    }

    static BiquadCoeffs makeCoeffs(double sr, int band, float freq, float q, float gainDb)
    {
        freq = clamp(freq, 10.0f, 0.45f * (float)sr);
        q = clamp(q, 0.1f, 18.0f);
        gainDb = clamp(gainDb, -15.0f, 15.0f);
        switch (band)
        {
            case 0:  return BiquadCoeffs::lowShelf(sr, freq, q, gainDb);
            case 3:  return BiquadCoeffs::highShelf(sr, freq, q, gainDb);
            default: return BiquadCoeffs::peak(sr, freq, q, gainDb);
        }
    }

    void applyPendingPreset()
    {
        const int preset = pendingPreset_.exchange(-1, std::memory_order_relaxed);
        if (preset < 0 || preset >= (int)presets_.size()) return;
        const Preset& p = presets_[(size_t)preset];
        for (int i = 0; i < kPreset; ++i) set(i, p.v[i]);
        notifyAllParametersToHost();  // every parameter, Preset included
    }

    // Push every parameter value to the host's screen model (see the
    // host screen sync note at parameterChanged). The guard stops a
    // host that echoes setParameter back in response to automate from
    // recursing into another notify round in the same call.
    void notifyAllParametersToHost()
    {
        if (notifyingHost_.exchange(true, std::memory_order_relaxed)) return;
        for (int i = 0; i < numParams(); ++i) notifyHostParameterChanged(i);
        notifyingHost_.store(false, std::memory_order_relaxed);
    }

    void syncHostAfterProgramChange()
    {
        const int program = currentProgram();
        if (program == lastProgram_.load(std::memory_order_relaxed)) return;
        lastProgram_.store(program, std::memory_order_relaxed);
        notifyAllParametersToHost();
    }

    void snapAll()
    {
        outGain_.snap(dbToGain(clamp(get(kOutput), -24.0f, 24.0f)));
        hpfLogFreq_.snap(std::log(clamp(get(kHpfFreq), 20.0f, 1000.0f)));
        hpfDirty_ = true;
        for (int b = 0; b < kNumBands; ++b)
        {
            Band& band = bands_[b];
            band.logFreq.snap(std::log(clamp(get(bandParam(b, kFreq)), 20.0f, 20000.0f)));
            band.gain.snap(clamp(get(bandParam(b, kGain)), -15.0f, 15.0f));
            band.logQ.snap(std::log(clamp(get(bandParam(b, kQ)), 0.1f, 18.0f)));
            band.dirty = true;
        }
    }

    double sr_ = 44100.0;
    Band bands_[kNumBands];
    StereoBiquad hpf1_, hpf2_;
    Smoother hpfLogFreq_, outGain_;
    bool hpfWasOn_ = false;
    bool hpfDirty_ = true;
    float hpfLastFreq_ = 0.0f;
    std::vector<Preset> presets_;
    std::atomic<int> pendingPreset_{-1};
    std::atomic<int> lastProgram_{-1};
    std::atomic<bool> notifyingHost_{false};
};

MPC_PLUGIN_ENTRY(EQ4)
