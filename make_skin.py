#!/usr/bin/env python3
"""Generate the hand-written EQ-4 skin (skins/TUI.json + Q-Links.json).

v1.1.0 knobs-only, ONE page (user: "z samymi pokretlami", "wszystko
na jednej stronie", "byleby nie zachodzilo na siebie" - no XY pad, no
graph). Four band rows (GAIN / FREQ / Q knobs + ON/OFF), right rail
HPF / HPF ON-OFF / OUTPUT, preset banner + Bypass on top. Every
control has clear space around it.

Q-Links (v1.1.6, MPC One+ banks): bank 1 LOW, bank 2 MID 1,
bank 3 MID 2, bank 4 HIGH (Gain, Freq, Q, On/Off each). Screen Mode
rows are Q13-16/Q9-12/Q5-8/Q1-4 (grid numbered from the bottom,
RowTopDown bank 1 = Q13-16); Program Mode Q1.. in band order.

Run from the SDK root:  python3 plugins/EQ-4/make_skin.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SKINS = os.path.join(HERE, "skins")

# Parameter indices (src/EQ4.cpp).
OUTPUT, BYPASS, HPF_ON, HPF_FREQ = 0, 1, 2, 3
PRESET = 20
PRESETS = ["Flat", "Vocal", "Drum Bus", "Bass Clean", "Air", "Comic POW"]
WHITE = "fff2f2f2"
ROW_Y = [235, 325, 415, 505]    # band row centres
COL_X = [400, 590, 780]         # Gain, Freq, Q knob centres
RAIL_X = 1115                   # HPF / Output knob centre


def band(b, which):  # which: 0 On, 1 Freq, 2 Gain, 3 Q
    return 4 + b * 4 + which


def bounds(x, y, w, h, focus="No", invalid="Show", visible="Always"):
    return {"version": 1, "acceptsHWFocus": focus,
            "showWhenDataModelInvalid": invalid, "whenVisible": visible,
            "boundsType": "Absolute", "bounds": f"{x} {y} {w} {h}"}


def entry(name, typ, data, x, y, w, h, param=None, focus="No", invalid="Show", visible="Always"):
    return {"version": 2,
            "componentData": {"version": 1, "name": name, "type": typ,
                              "data": data},
            "handle remapping": {"version": 1, "map": (
                [{"key": "Data", "value": f"Parameter {param}"}]
                if param is not None else [])},
            "bounds": bounds(x, y, w, h, focus, invalid, visible)}


def label(text, x, y, w, h, size=28, colour=WHITE):
    return entry(f"label {text}", "Label",
                 {"version": 1,
                  "textStyle": {"version": 1,
                                "font": {"version": 1, "name": "Titillium Web",
                                         "style": "Bold", "height": float(size)},
                                "colour": colour,
                                "justification": "horizontallyCentred",
                                "case": "Original"},
                  "type": "Text", "handleName": "Data", "text": text},
                 x, y, w, h, param=0)


def control(name, typ, param, x, y, w, h):
    return entry(name, typ, {"version": 1, "handleName": "Data"},
                 x, y, w, h, param=param, focus="Yes", invalid="Hide")


def focus(w, h):
    # Invisible focus ring: the MPC draws the Focus widget whenever
    # whenVisible allows it - with "Always" every control got an orange
    # rectangle on hardware (user photos 2026-12-23). The user wants no
    # frames around knobs at all, so the ring is transparent and only
    # ever shown while focussed. outlineThickness stays 1.0 (last
    # working package): 0.0 is a suspect in the 1.1.3 failure to
    # load on the MPC One+; transparent colours hide the ring.
    return entry("focus", "Focus",
                 {"version": 1, "backgroundColour": "00000000",
                  "outlineColour": "00000000", "backgroundInset": 4.0,
                  "outlineThickness": 1.0}, 0, 0, w, h,
                 visible="WhenFocussed")


def value_label(w, y, size=28, x=0):
    return entry("value", "Label",
                 {"version": 1,
                  "textStyle": {"version": 1,
                                "font": {"version": 1, "name": "Titillium Web",
                                         "style": "Bold", "height": float(size)},
                                "colour": WHITE,
                                "justification": "horizontallyCentred",
                                "case": "Original"},
                  "type": "Value", "handleName": "Data"}, x, y, w, 40)


def actions(overlay):
    return [{"version": 1, "onAction": "Mouse Down", "handler": "Q-Link",
             "handleName": "Data", "additionalData": ""},
            {"version": 1, "onAction": "Double Click",
             "handler": "Show Overlay", "handleName": "Data",
             "additionalData": overlay},
            {"version": 1, "onAction": "Enter Pressed",
             "handler": "Show Overlay", "handleName": "Data",
             "additionalData": overlay}]


def component(acts, children):
    return {"version": 2, "actions": acts,
            "backgroundData": {"version": 1,
                               "focussed": {"version": 1, "colour": "00000000",
                                            "image": ""},
                               "unfocussed": {"version": 1, "colour": "00000000",
                                              "image": ""}},
            "ignoreMousePresses": False, "disableCoarseDataWheel": False,
            "componentsData": children}


def knob_def(overlay):
    # 170x88: 84px knob left, value to its right, nothing touching.
    knob = entry("knob", "Knob",
                 {"version": 2, "knobType": "FilmStrip",
                  "filmStrip": "knob_big.png", "numFrames": 127,
                  "invert": False, "handleName": "Data"},
                 0, 2, 84, 84)
    return component(actions(overlay),
                     [focus(170, 88), knob,
                      value_label(80, 26, size=23, x=88)])


def pill_def(on_img, off_img, w=190, h=58):
    btn = entry("pill", "Button",
                {"version": 2, "onImage": on_img, "offImage": off_img,
                 "buttonId": 1, "numButtonsInGroup": 1,
                 "handleName": "Data", "gestureBehaviour": "Instant"},
                0, 0, w, h)
    return component(actions("knob overlay"), [focus(w, h), btn])


def preset_def():
    return component(actions("menu overlay"),
                     [focus(480, 56), value_label(480, 24, size=28)])


def overlay_def(kind, extra):
    data = {"version": 1,
            "actions": [{"version": 1, "onAction": "Focus Lost",
                         "handler": "Focus Lost", "handleName": "Focus Lost",
                         "additionalData": ""}],
            "handleName": "Data"}
    data.update(extra)
    return component([], [entry("overlay", kind, data, 0, 0, 1280, 800)])


DEFS = [
    ("knobBig", knob_def("knob overlay")),
    ("knobBipolar", knob_def("knob overlay bipolar")),
    ("bypassBtn", pill_def("bypass_on.png", "bypass_off.png")),
    ("onBtn", pill_def("on_on.png", "on_off.png", w=120, h=48)),
    ("presetSel", preset_def()),
    ("knob overlay", overlay_def("KnobOverlay",
                                 {"overlayType": "Knob With Header",
                                  "scaleType": "Linear",
                                  "polarityType": "Unipolar",
                                  "showMinusSign": True})),
    ("knob overlay bipolar", overlay_def("KnobOverlay",
                                         {"overlayType": "Knob With Header",
                                          "scaleType": "Linear",
                                          "polarityType": "Bipolar",
                                          "showMinusSign": True})),
    ("menu overlay", overlay_def("MenuOverlay", {"withNumbers": False})),
]


def tab(name, fn, bg, comps):
    return {"version": 1, "tabName": name, "fnKeyIndex": fn,
            "fnKeySubIndex": 0,
            "componentDefinition": {
                "version": 2, "actions": [],
                "backgroundData": {"version": 1,
                                   "focussed": {"version": 1,
                                                "colour": "ff232b33",
                                                "image": bg},
                                   "unfocussed": {"version": 1,
                                                  "colour": "ff232b33",
                                                  "image": bg}},
                "ignoreMousePresses": False, "disableCoarseDataWheel": False,
                "componentsData": comps},
            # Non-empty qlinkBoundsData restored from the last
            # working package (1.1.2): [] in 1.1.3 made the plugin
            # fail to load on the MPC One+ (firmware does not
            # tolerate it in TUI, whatever the SDK docs say).
            "qlinkBoundsData": ["356 4 889 547"]}


def knob_at(name, typ, param, cx, cy):
    return control(name, typ, param, cx - 42, cy - 44, 170, 88)


def header(text, cx, y=156, size=25):
    return label(text, cx - 70, y, 140, 34, size=size)


def main_tab():
    comps = [header("GAIN", COL_X[0] + 42), header("FREQ", COL_X[1] + 42),
             header("Q", COL_X[2] + 42), header("ON/OFF", 975),
             header("HPF", RAIL_X, y=164, size=23),
             header("HPF ON/OFF", RAIL_X, y=294, size=22),
             header("OUTPUT", RAIL_X, y=398, size=23)]
    comps.append(control("Preset", "presetSel", PRESET, 400, 8, 480, 56))
    comps.append(control("Bypass", "bypassBtn", BYPASS, 1052, 6, 190, 58))
    for b in range(4):
        cy = ROW_Y[b]
        comps.append(knob_at("Gain", "knobBipolar", band(b, 2), COL_X[0], cy))
        comps.append(knob_at("Freq", "knobBig", band(b, 1), COL_X[1], cy))
        comps.append(knob_at("Q", "knobBig", band(b, 3), COL_X[2], cy))
        comps.append(control("On", "onBtn", band(b, 0), 915, cy - 24, 120, 48))
    comps.append(knob_at("HpfFreq", "knobBig", HPF_FREQ, RAIL_X, 240))
    comps.append(control("HpfOn", "onBtn", HPF_ON, 1060, 328, 120, 48))
    comps.append(knob_at("Output", "knobBipolar", OUTPUT, RAIL_X, 472))
    return tab("EQ-4", 0, "main_bg.jpg", comps)


def qlinks():
    # v1.1.6: Q-Links ran backwards on the MPC One+ (user report).
    # The 4x4 grid is numbered from the bottom-left (top row Q13-16)
    # and RowTopDown makes bank 1 = Q13-16, bank 2 = Q9-12, bank 3 =
    # Q5-8, bank 4 = Q1-4, so putting LOW in Q1-4 made bank 1 HIGH.
    # Screen Mode now: bank 1 (Q13-16) LOW, bank 2 (Q9-12) MID 1,
    # bank 3 (Q5-8) MID 2, bank 4 (Q1-4) HIGH, each Gain/Freq/Q/
    # On/Off in screen order. Program Mode Q1.. from LOW (GATE/GLUE/ECHO pattern). HPF and OUTPUT have
    # no Q-Link slot left (16 taken by the bands) - touch only.
    # Bank Direction stays "RowTopDown" (load-failure lesson).
    bands = [[band(b, 2), band(b, 1), band(b, 3), band(b, 0)]
             for b in range(4)]
    screen, program = {}, {}
    for b, params in enumerate(bands):
        for i, p_ in enumerate(params):
            screen[f"Q-Link {13 - b * 4 + i}"] = p_
            program[f"Q-Link {b * 4 + i + 1}"] = p_
    screen = {f"Q-Link {n}": screen[f"Q-Link {n}"] for n in range(1, 17)}
    program = {f"Q-Link {n}": program[f"Q-Link {n}"] for n in range(1, 17)}
    rows = [{"Tab": 1, "SubTab": 1,
             "Bank Direction": "RowTopDown", "Q-Links": screen}]
    return {"version": 4,
            "info": {"version": 1, "type": "CompleteDescription"},
            "Screen Mode Q-Links": {"version": 4, "map": rows},
            "Program Mode Q-Links": program}

def main():
    os.makedirs(SKINS, exist_ok=True)
    replacement = [{"key": f"Parameter {BYPASS}", "value": ["Off", "On"]},
                   {"key": f"Parameter {HPF_ON}", "value": ["Off", "On"]},
                   {"key": f"Parameter {PRESET}", "value": PRESETS}]
    for b in range(4):
        replacement.append({"key": f"Parameter {band(b, 0)}",
                            "value": ["Off", "On"]})
    tabs = [main_tab()]
    tui = {"pageData": {
        "version": 1,
        "componentDefinitions": {
            "version": 2, "importFiles": [],
            "localComponentDefinitions": [{"key": k, "value": v}
                                          for k, v in DEFS]},
        "replacementStrings": replacement,
        "info": {"version": 1, "type": "CompleteDescription"},
        "tabs": tabs}}
    with open(os.path.join(SKINS, "TUI.json"), "w") as f:
        json.dump(tui, f, indent=1)
    with open(os.path.join(SKINS, "Q-Links.json"), "w") as f:
        json.dump(qlinks(), f, indent=1)
    print("skins/TUI.json + skins/Q-Links.json written")


if __name__ == "__main__":
    main()
