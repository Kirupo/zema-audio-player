"""Zema v3 enclosure - parametric CadQuery model.

Frame: X right, Y up (= -KiCad y), Z up. Origin = KiCad (126, 148) (board centre), Z = 0 on the PCB top.
Every position below is read off v3/pcb/kicad/ZemaV3.kicad_pcb (KiCad mm, converted with K()).

Stack (mm):
  lid 1.2 | bare LCD panel 2.0 (held in a frame under the lid) | 3.7 free space over the PCB | PCB 1.6 | foam 0.5 | LiPo 5.0 | gap 0.2 | floor 1.2
  -> 15.4 mm thick, 55.8 x 106.6 mm outside. The inside height is set by C17/C18 (5.4 mm tall), not the display (the extra length at the bottom houses the ESP32 antenna,
     which must overhang the PCB with no copper or metal under it).

ASSUMED (measure your parts and change the numbers in this block):
  * Bare 2.0in ST7789 240x320 IPS panel, EastRising ER-TFT020-3: 34.6 x 47.8 x 2.0 mm (datasheet),
    active area 30.6 x 40.8 mm, assumed centred. 14-pin 0.5 mm FPC tail on the TOP short edge,
    folded down into J5 (Hirose FH12-14S-0.5SH). Mount the panel FPC-up and rotate the image 180 deg in firmware.
  * LiPo 60 x 35 x 5 mm (same cell as Zema Slim).
"""
import cadquery as cq

# ------------------------------------------------------------------ parameters
PCB_W, PCB_H, PCB_R, PCB_T = 52.0, 96.0, 4.0, 1.6
ANT = 7.0                                       # antenna overhang room below the PCB bottom edge
CLR, WALL = 0.3, 1.6
FLOOR, LID_T = 1.2, 1.2
PANEL = (34.6, 47.8, 2.0)                       # ER-TFT020-3 outline w, h, t
TALLEST = 5.4                                   # C17/C18 electrolytics
INNER_TOP = TALLEST + 0.3                       # underside of the lid, above the PCB top
FRAME_W = 0.9                                   # panel frame wall (printed with the lid)
FRAME_CLR = 0.15                                # panel-to-frame gap per side
BAT = (35.0, 60.0, 5.0)                         # LiPo w (X), h (Y), t
FOAM = 0.5
Z_BAT_TOP = -PCB_T - FOAM
Z_FLOOR_TOP = Z_BAT_TOP - BAT[2] - 0.2
Z_BOTTOM = Z_FLOOR_TOP - FLOOR
Z_TOP = INNER_TOP + LID_T
BOSS_D, PILOT_D, SCREW_D, HEAD_D = 4.6, 1.6, 2.4, 4.2
KEY_H = 4.3                                     # PTS645 SMD tact switch height
CAP_D, CAP_HOLE, CAP_FLANGE = 6.0, 6.5, 8.0


def K(kx, ky):                                  # KiCad mm -> model XY
    return (kx - 126.0, -(ky - 148.0))


# cavity in model coords: PCB outline grown by CLR, plus the antenna bay at the bottom
CAV_W = PCB_W + 2 * CLR
CAV_TOP, CAV_BOT = K(0, 100 - CLR)[1], K(0, 196 + ANT + CLR)[1]
CAV_H, CAV_CY = CAV_TOP - CAV_BOT, (CAV_TOP + CAV_BOT) / 2
OUT_W, OUT_H, OUT_R = CAV_W + 2 * WALL, CAV_H + 2 * WALL, PCB_R + CLR + WALL

HOLES = [K(104, 150), K(148, 104), K(104, 192.5)]
KEYS = {"VOL+": K(120, 168), "PLAY": K(120, 179), "VOL-": K(120, 190), "PREV": K(109, 179), "NEXT": K(131, 179)}
PINHOLES = {"RESET": K(146.5, 182), "BOOT": K(146.5, 187)}      # press with a paper clip
LEDS = {"CHG": K(148.3, 123.4), "FULL": K(148.3, 125.6)}   # next to the USB-C port
LCD_MOD = (K(126, 133), PANEL[0], PANEL[1])
LCD_VIEW = (K(126, 133), 30.6, 40.8)
WINDOW = (31.6, 41.8)
ACRYLIC = (35.0, 45.0, 1.0)
JACK = (K(103.95, 100), 2.6, 6.5)              # top wall: centre XY (x used), z, hole dia
USB = (K(152, 132), 1.6, 9.8, 4.0)             # right wall: centre (y used), z, width (Y), height (Z)
SD = (K(152, 150), 0.9, 13.0, 2.6)             # right wall: microSD slot
SLIDE = (K(152, 116), 1.95, 11.0, 3.9)           # right wall: slide-switch lever slot


def rrect(w, h, r, t):
    return cq.Workplane("XY").rect(w, h).extrude(t).edges("|Z").fillet(r)


def cavity(t, grow=0.0):
    return rrect(CAV_W + 2 * grow, CAV_H + 2 * grow, PCB_R + CLR + grow, t).translate((0, CAV_CY, 0))


def outer(t):
    return rrect(OUT_W, OUT_H, OUT_R, t).translate((0, CAV_CY, 0))


# ------------------------------------------------------------------ base: tray from the floor to the PCB top
def make_base():
    base = outer(-Z_BOTTOM).translate((0, 0, Z_BOTTOM)).cut(cavity(-Z_FLOOR_TOP + 1).translate((0, 0, Z_FLOOR_TOP)))
    # 0.8 mm ledge under the PCB edge (not under the antenna bay)
    ring = rrect(CAV_W, PCB_H + 2 * CLR, PCB_R + CLR, -PCB_T - Z_FLOOR_TOP).translate((0, 0, Z_FLOOR_TOP)) \
        .cut(rrect(PCB_W - 1.6, PCB_H - 1.6, PCB_R - 0.8, 30).translate((0, 0, Z_FLOOR_TOP - 1)))
    wx0, wy0 = K(130.0, 176.0); wx1, _ = K(149.0, 0)
    ring = ring.cut(cq.Workplane("XY").box(wx1 - wx0, 40, 20, centered=(False, True, True)).translate((wx0, wy0 - 20, 0)))
    base = base.union(ring)
    for x, y in HOLES:
        boss = cq.Workplane("XY").circle(BOSS_D / 2).extrude(-PCB_T - Z_FLOOR_TOP).translate((x, y, Z_FLOOR_TOP))
        base = base.union(boss)
        base = base.cut(cq.Workplane("XY").circle(SCREW_D / 2).extrude(30).translate((x, y, Z_BOTTOM - 1)))
        base = base.cut(cq.Workplane("XY").circle(HEAD_D / 2).extrude(1.0 + 0.7).translate((x, y, Z_BOTTOM - 1)))
    # battery fence behind the display
    bx, by = K(126, 136)
    fence = rrect(BAT[0] + 2.6, BAT[1] + 2.6, 1.5, 0.8).cut(rrect(BAT[0] + 0.6, BAT[1] + 0.6, 0.5, 2).translate((0, 0, -0.5)))
    base = base.union(fence.translate((bx, by, Z_FLOOR_TOP)))
    # engraved name on the back
    base = base.cut(cq.Workplane("XY").text("ZEMA", 7, 0.5, halign="center", valign="center", kind="bold")
                    .mirror("YZ").translate((0, -10, Z_BOTTOM - 0.01)))
    return base


# ------------------------------------------------------------------ lid
def make_lid():
    lid = outer(Z_TOP).cut(cavity(INNER_TOP).translate((0, 0, -0.01)))
    (vx, vy), _, _ = LCD_VIEW
    lid = lid.cut(cq.Workplane("XY").rect(*WINDOW).extrude(20).edges("|Z").fillet(1.5).translate((vx, vy, 0)))
    lid = lid.cut(cq.Workplane("XY").rect(ACRYLIC[0] + 0.3, ACRYLIC[1] + 0.3).extrude(ACRYLIC[2] + 0.01)
                  .edges("|Z").fillet(1.5).translate((vx, vy, INNER_TOP - 0.01)))
    # pocket for the audio jack, which sits in the rounded top-left corner of the PCB
    (jx0, jy0), (jx1, jy1) = K(100.0, 99.6), K(108.0, 117.2)
    lid = lid.cut(cq.Workplane("XY").box(jx1 - jx0, jy0 - jy1, 5.4, centered=False).translate((jx0, jy1, -0.01)))
    for x, y in KEYS.values():
        lid = lid.cut(cq.Workplane("XY").circle(CAP_HOLE / 2).extrude(20).translate((x, y, 0)))
    for x, y in list(PINHOLES.values()) + list(LEDS.values()):
        lid = lid.cut(cq.Workplane("XY").circle(0.75).extrude(20).translate((x, y, 0)))
    for x, y in HOLES:
        boss = cq.Workplane("XY").circle(BOSS_D / 2).extrude(INNER_TOP).translate((x, y, 0))
        lid = lid.union(boss).cut(cq.Workplane("XY").circle(PILOT_D / 2).extrude(INNER_TOP - 0.6).translate((x, y, -0.01)))
    # frame that holds the bare panel against the window; gap in the top wall for the FPC tail
    (mx, my), mw, mh = LCD_MOD
    fw, fh, ft = mw + 2 * (FRAME_CLR + FRAME_W), mh + 2 * (FRAME_CLR + FRAME_W), PANEL[2]
    frame = rrect(fw, fh, 1.0, ft).cut(cq.Workplane("XY").rect(mw + 2 * FRAME_CLR, mh + 2 * FRAME_CLR).extrude(ft + 2).translate((0, 0, -1)))
    frame = frame.cut(cq.Workplane("XY").box(16.0, 4, ft + 2).translate((0, fh / 2, ft / 2)))
    lid = lid.union(frame.translate((mx, my, INNER_TOP - ft - 0.01)))
    lid = lid.cut(cq.Workplane("XY").text("ZEMA", 4.0, 0.4, halign="center", valign="center", kind="bold")
                  .translate((K(140, 192)[0], K(140, 192)[1], Z_TOP - 0.4)))
    return lid


def wall_cuts(shape):
    (jx, _), jz, jd = JACK
    shape = shape.cut(cq.Workplane("XZ").circle(jd / 2).extrude(-10).translate((jx, CAV_TOP - 4, jz)))
    for (cx, cy), cz, cw, ch in (USB, SD, SLIDE):
        shape = shape.cut(cq.Workplane("YZ").rect(cw, ch).extrude(10).translate((cx - 4, cy, cz)))
    return shape


def make_cap(x, y):
    flange = cq.Workplane("XY").circle(CAP_FLANGE / 2).extrude(INNER_TOP - KEY_H - 0.05)
    stem = cq.Workplane("XY").circle(CAP_D / 2).extrude(LID_T + 0.8).translate((0, 0, INNER_TOP - KEY_H - 0.05))
    cap = flange.union(stem).faces(">Z").edges().fillet(0.6)
    return cap.translate((x, y, KEY_H))


def make_acrylic():
    (vx, vy), _, _ = LCD_VIEW
    return cq.Workplane("XY").rect(ACRYLIC[0], ACRYLIC[1]).extrude(ACRYLIC[2]).edges("|Z").fillet(1.5) \
        .translate((vx, vy, INNER_TOP))


# ------------------------------------------------------------------ reference parts (for the fit check, not printed)
def ref_parts():
    parts = {}

    def box(name, kx0, ky0, kx1, ky1, z0, h):
        (x0, y0), (x1, y1) = K(kx0, ky0), K(kx1, ky1)
        parts[name] = cq.Workplane("XY").box(abs(x1 - x0), abs(y1 - y0), h, centered=(True, True, False)) \
            .translate(((x0 + x1) / 2, (y0 + y1) / 2, z0))
    pcb = rrect(PCB_W, PCB_H, PCB_R, PCB_T).translate((0, 0, -PCB_T))
    for x, y in HOLES:
        pcb = pcb.cut(cq.Workplane("XY").circle(1.1).extrude(5).translate((x, y, -3)))
    parts["PCB"] = pcb
    (mx, my), mw, mh = LCD_MOD
    parts["LCD_panel"] = cq.Workplane("XY").box(mw, mh, PANEL[2], centered=(True, True, False)) \
        .translate((mx, my, INNER_TOP - PANEL[2] - 0.02))
    box("FPC_J5", 117.95, 100.45, 130.05, 107.5, 0, 2.0)
    box("Q1_R30_R31", 132.4, 104.1, 142.2, 110.2, 0, 1.2)
    box("Jack_J4", 100.35, 100.0, 107.55, 116.8, 0, 5.0)
    box("C17", 100.85, 118.45, 107.55, 127.55, 0, 5.4)
    box("C18", 100.85, 129.45, 107.55, 138.55, 0, 5.4)
    box("USB_C_J1", 144.6, 127.5, 152.4, 136.5, 0, 3.2)
    box("SW1_slide", 144.75, 110.8, 153.5, 121.2, 0, 3.6)
    box("microSD_J6", 134.2, 143.0, 152.0, 157.0, 0, 1.9)
    for n, (kx, ky) in zip(KEYS, [(120, 168), (120, 179), (120, 190), (109, 179), (131, 179)]):
        box("SW_" + n, kx - 3, ky - 3, kx + 3, ky + 3, 0, KEY_H)
    box("ESP32_WROOM_back", 130.5, 176.6, 148.5, 202.2, -PCB_T - 3.1, 3.1)
    box("J3_pins_back", 148.5, 159.5, 150.5, 175.0, -PCB_T - 3.0, 3.0)
    box("J2_JST_back", 102.5, 156.0, 110.3, 162.0, -PCB_T - 4.5, 4.5)
    bx, by = K(126, 136)
    parts["LiPo"] = cq.Workplane("XY").box(BAT[0], BAT[1], BAT[2], centered=(True, True, False)) \
        .translate((bx, by, Z_BAT_TOP - BAT[2]))
    return parts


if __name__ == "__main__":
    import json, os, sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(f"{out}/step", exist_ok=True)
    os.makedirs(f"{out}/stl", exist_ok=True)
    base, lid = wall_cuts(make_base()), wall_cuts(make_lid())
    caps = {n: make_cap(x, y) for n, (x, y) in KEYS.items()}
    acr = make_acrylic()
    refs = ref_parts()
    printed = {"Base": base, "Lid": lid, "Window_acrylic": acr, **{"Cap_" + n: c for n, c in caps.items()}}
    for n, s in [("ZemaV3_Base", base), ("ZemaV3_Lid", lid), ("ZemaV3_KeyCap", make_cap(0, 0)), ("ZemaV3_Window_acrylic", acr)]:
        cq.exporters.export(s, f"{out}/step/{n}.step")
        cq.exporters.export(s, f"{out}/stl/{n}.stl")
    # fit check: every printed part against every reference part
    report = {"interferences_mm3": {}, "outside_mm": [round(OUT_W, 2), round(OUT_H, 2), round(Z_TOP - Z_BOTTOM, 2)]}
    for pn, p in printed.items():
        for rn, r in refs.items():
            v = p.intersect(r).val().Volume() if p.intersect(r).solids().size() else 0.0
            if v > 0.01:
                report["interferences_mm3"][f"{pn} x {rn}"] = round(v, 3)
    asm = cq.Assembly(name="ZemaV3")
    asm.add(base, name="Base", color=cq.Color(0.16, 0.17, 0.19))
    asm.add(lid, name="Lid", color=cq.Color(0.86, 0.55, 0.20))
    asm.add(acr, name="Window", color=cq.Color(0.6, 0.75, 0.85, 0.35))
    for n, c in caps.items():
        asm.add(c, name="Cap_" + n, color=cq.Color(0.12, 0.12, 0.12))
    for n, r in refs.items():
        asm.add(r, name="ref_" + n, color=cq.Color(0.05, 0.4, 0.2) if n == "PCB" else cq.Color(0.5, 0.5, 0.55))
    asm.save(f"{out}/step/ZemaV3_Assembly_reference.step")
    for n, r in refs.items():
        cq.exporters.export(r, f"{out}/stl/ref_{n}.stl")
    for n, c in caps.items():
        cq.exporters.export(c, f"{out}/stl/Cap_{n}.stl")
    json.dump(report, open(f"{out}/step/fit_report.json", "w"), indent=2)
    print(json.dumps(report, indent=2))
