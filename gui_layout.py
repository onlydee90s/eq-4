#!/usr/bin/env python3
"""gui_layout.py - desktop skin for EQ-4 (MPC Software plugin window).

Why: without Plugin Skins/GUI-Popout.json (or GUI.json) MPC Software
shows generic parameter sliders instead of the MAG skin (the EQ-8
1.4.2 lesson; docs/desktop-gui.md: GUI-Popout.json, then GUI.json,
then TUI.json scaled, then generic sliders).

Layout: the standalone one-page layout 1:1 on the same panel artwork
(skins/main_bg.jpg, 1280x628 design px, scale 0.75 -> 960x471 on
screen): comic preset banner top-centre (a drop-down showing the
preset name, like the touch banner), BYPASS top-right, four band rows
(Gain/Freq/Q + ON/OFF) and the HPF/OUTPUT rail.
Same knob film strips and pill art as the touch skin, controls
directly on the panel (no darkened plates, no frames around knobs).
Same uid, DSP, parameters, presets and Q-Links as standalone
(Q-Links live in Q-Links.json/TUI.json, untouched).

Run from the SDK root after a build (needs build/params.json):
  python3 plugins/EQ-4/gui_layout.py
Writes skins/GUI-Popout.json and an identical skins/GUI.json.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from gui_builder import Layout  # noqa: E402

SKINS = os.path.join(HERE, "skins")
W, H = 1280, 628
WHITE, MUTED, ORANGE = "fff2f2f2", "ffb9c0c7", "fff5821f"


def button(L, param, x, y, w, h, on_image, off_image):
    """A GuiButton with the touch skin's own pill art (exact size)."""
    L.images.update((on_image, off_image))
    data = {"version": 2, "onImage": on_image, "offImage": off_image,
            "buttonId": 1, "numButtonsInGroup": 1, "handleName": "Data",
            "gestureBehaviour": "Instant"}
    return [L._entry("button", "GuiButton", data, (x, y, w, h),
                     L._bound(param), None, True)]


def label(L, text, cx, y, w=220, h=36, size=28, colour=WHITE):
    return L.text(text, cx - w // 2, y, w, h, size, colour, "Bold",
                  just="horizontallyCentred verticallyCentred")


def value(L, param, cx, y, w=220, h=40, size=28):
    return L.value(param, cx - w // 2, y, w, h, size, WHITE,
                   just="horizontallyCentred verticallyCentred")


def knob(L, param, cx, cy, size, kind):
    return L.knob(param, cx - size // 2, cy - size // 2, kind=kind)


def layout():
    L = Layout(os.path.join(HERE, "build", "params.json"),
               accent=ORANGE, text=WHITE, dim=MUTED,
               background="ff141a20", panel="ff1d262e", rule="ff3a4652")

    L.add_strip("eq4", "knob_big.png", 84, 84, frames=127)
    # Parameter indices (src/EQ4.cpp): 0 Output, 1 Bypass, 2 HPF On,
    # 3 HPF Freq, per band On/Freq/Gain/Q (base 4, stride 4), 20 Preset.
    root = []
    root += L.combo(20, 420, 16, 440, 44)  # preset window in the banner
    root += button(L, 1, 1052, 6, 190, 58, "bypass_on.png", "bypass_off.png")
    for text, cx in (("GAIN", 442), ("FREQ", 632), ("Q", 822), ("ON/OFF", 975)):
        root += label(L, text, cx, 156, w=140, h=34, size=25)
    root += label(L, "HPF", 1115, 164, w=140, h=34, size=23)
    root += label(L, "HPF ON/OFF", 1115, 294, w=180, h=34, size=22)
    root += label(L, "OUTPUT", 1115, 398, w=160, h=34, size=23)
    # Four band rows: Gain / Freq / Q knobs (value right of the knob,
    # as on the touch page) + ON/OFF pill. Band names are in the art.
    for b, cy in enumerate((235, 325, 415, 505)):
        base = 4 + b * 4
        for param, cx in ((base + 2, 400), (base + 1, 590), (base + 3, 780)):
            root += knob(L, param, cx, cy, 84, "eq4")
            root += value(L, param, cx + 86, cy - 18, w=80, size=24)
        root += button(L, base, 915, cy - 24, 120, 48,
                       "on_on.png", "on_off.png")
    # Right rail: HPF knob, HPF ON/OFF, OUTPUT.
    root += knob(L, 3, 1115, 240, 84, "eq4")
    root += value(L, 3, 1201, 222, w=80, size=24)
    root += button(L, 2, 1060, 328, 120, 48, "on_on.png", "on_off.png")
    root += knob(L, 0, 1115, 472, 84, "eq4")
    root += value(L, 0, 1201, 454, w=80, size=24)

    L.save(os.path.join(SKINS, "GUI-Popout.json"), "EQ-4", root, W, H,
           scale=0.75, background_image="main_bg.jpg")
    # Identical copy under the shared fallback name (docs/desktop-gui.md 1).
    shutil.copyfile(os.path.join(SKINS, "GUI-Popout.json"),
                    os.path.join(SKINS, "GUI.json"))
    print("skins/GUI.json written (identical fallback copy)")


if __name__ == "__main__":
    layout()
