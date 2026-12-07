"""Zema Slim enclosure - parametric CadQuery model (rev A).

Frame: X right, Y up (= -KiCad y), Z up, origin at the board centre (KiCad 100, 100), Z = 0 on the PCB top.
All part positions are read off pcb/kicad/ZemaSlim.kicad_pcb (see K() below).
Parts: base (tray + battery bay), lid (OLED window, 5 key holes), 5 key caps, acrylic window (laser DXF).
Stack (mm): floor 1.0 | gap 0.2 | LiPo 60x35x5 | lead/foam 1.5 | PCB 1.6 | parts <= 5.0 | lid 1.2  ->  15.8 thick.
"""
import cadquery as cq

# ------------------------------------------------------------------ parameters
PCB_W, PCB_H, PCB_R, PCB_T = 80.0, 50.0, 4.0, 1.6
CLR, WALL = 0.3, 1.6                          # board-to-wall gap, wall thickness
FLOOR, LID_T = 1.0, 1.2
INNER_TOP = 5.3                               # inside of the lid above the PCB top
BAT = (60.0, 35.0, 5.0)                       # 1S LiPo 1200 mAh, 60 x 35 x 5
BAT_GAP_TOP = 1.5                             # trimmed THT leads + foam tape
Z_BAT_TOP = -PCB_T - BAT_GAP_TOP
Z_FLOOR_TOP = Z_BAT_TOP - BAT[2] - 0.2
Z_BOTTOM = Z_FLOOR_TOP - FLOOR
Z_TOP = INNER_TOP + LID_T
OUT_W, OUT_H = PCB_W + 2 * (CLR + WALL), PCB_H + 2 * (CLR + WALL)
OUT_R = PCB_R + CLR + WALL
BOSS_D, PILOT_D, SCREW_D, HEAD_D = 4.6, 1.6, 2.4, 4.2   # M2 self-tapping screw from the bottom into the lid bosses
KEY_H = 5.0                                   # 6x6 tact switch height (6x6x5)
CAP_D, CAP_HOLE, CAP_FLANGE = 5.8, 6.3, 7.8

def K(kx, ky):                                # KiCad mm -> model XY
    return (kx - 100.0, -(ky - 100.0))

HOLES = [K(94, 78), K(137.3, 88), K(62.5, 122), K(114.8, 122.8)]
KEYS = {"VOL+": K(104, 81.5), "PLAY": K(104, 90), "VOL-": K(104, 99.25), "PREV": K(94.5, 90), "NEXT": K(113.5, 90)}
OLED_MOD = (K(75.4, 90.3), 27.3, 27.8)       # module centre, w, h (header at the top edge)
OLED_VIEW = (K(75.4, 89.95), 21.74, 10.86)   # active area centre, w, h - measure your module and adjust
WINDOW = (25.0, 14.0)                         # opening in the lid
ACRYLIC = (28.0, 17.0, 1.0)                   # clear window glued into a pocket on the underside
JACK = (K(140, 81.15), 2.5, 6.5)              # right wall: centre XY, z, hole dia
SD = (K(140, 112.0), 1.9, 13.0, 3.0)          # right wall: centre, z, width (Y), height (Z)
USB = (K(100, 125), 2.6, 9.6, 4.0)            # bottom wall: centre, z, width (X), height (Z)
SLIDE = (K(70, 125), 1.75, 7.5, 3.0)          # bottom wall: slide-switch lever slot

def rrect(w, h, r, t):
    return cq.Workplane("XY").rect(w, h).extrude(t).edges("|Z").fillet(r)

# ------------------------------------------------------------------ base: tray from the floor to the PCB top
def make_base():
    body = rrect(OUT_W, OUT_H, OUT_R, 0 - Z_BOTTOM).translate((0, 0, Z_BOTTOM))
    cavity = rrect(PCB_W + 2 * CLR, PCB_H + 2 * CLR, PCB_R + CLR, 0 - Z_FLOOR_TOP + 1).translate((0, 0, Z_FLOOR_TOP))
    base = body.cut(cavity)
    # PCB ledge all round (0.8 wide) at the PCB bottom
    ledge = rrect(PCB_W + 2 * CLR, PCB_H + 2 * CLR, PCB_R + CLR, -PCB_T - Z_FLOOR_TOP).translate((0, 0, Z_FLOOR_TOP)) \
        .cut(rrect(PCB_W - 1.6, PCB_H - 1.6, PCB_R - 0.8, 20).translate((0, 0, Z_FLOOR_TOP - 1)))
    base = base.union(ledge)
    # bosses under the 4 PCB holes, screw clearance + head counterbore from below
    for x, y in HOLES:
        boss = cq.Workplane("XY").circle(BOSS_D / 2).extrude(-PCB_T - Z_FLOOR_TOP).translate((x, y, Z_FLOOR_TOP))
        base = base.union(boss)
        base = base.cut(cq.Workplane("XY").circle(SCREW_D / 2).extrude(20).translate((x, y, Z_BOTTOM - 1)))
        base = base.cut(cq.Workplane("XY").circle(HEAD_D / 2).extrude(1.0 + 0.6).translate((x, y, Z_BOTTOM - 1)))
    # battery locating fence (0.8 high) on the floor
    fence = rrect(BAT[0] + 2.6, BAT[1] + 2.6, 1.5, 0.8).cut(rrect(BAT[0] + 0.6, BAT[1] + 0.6, 0.5, 2).translate((0, 0, -0.5)))
    base = base.union(fence.translate((0, 0, Z_FLOOR_TOP)))
    return base

# ------------------------------------------------------------------ lid: top plate + skirt down to the PCB top
def make_lid():
    body = rrect(OUT_W, OUT_H, OUT_R, Z_TOP).translate((0, 0, 0))
    cavity = rrect(PCB_W + 2 * CLR, PCB_H + 2 * CLR, PCB_R + CLR, INNER_TOP + 0.0).translate((0, 0, -0.01))
    lid = body.cut(cavity)
    (vx, vy), _, _ = OLED_VIEW
    lid = lid.cut(cq.Workplane("XY").rect(*WINDOW).extrude(10).edges("|Z").fillet(1.0).translate((vx, vy, 0)))
    lid = lid.cut(cq.Workplane("XY").rect(ACRYLIC[0] + 0.3, ACRYLIC[1] + 0.3).extrude(ACRYLIC[2]).translate((vx, vy, INNER_TOP - 0.2)))
    for x, y in KEYS.values():
        lid = lid.cut(cq.Workplane("XY").circle(CAP_HOLE / 2).extrude(10).translate((x, y, 0)))
    for x, y in HOLES:
        boss = cq.Workplane("XY").circle(BOSS_D / 2).extrude(INNER_TOP).translate((x, y, 0))
        lid = lid.union(boss).cut(cq.Workplane("XY").circle(PILOT_D / 2).extrude(INNER_TOP - 0.6).translate((x, y, -0.01)))
    # engraved key icons + name (0.4 deep)
    lid = lid.cut(cq.Workplane("XY").text("ZEMA", 5.5, 0.4, halign="center", valign="center", kind="bold")
                  .translate((25, -16, Z_TOP - 0.4)))
    return lid

def wall_cuts(shape):
    (jx, jy), jz, jd = JACK
    shape = shape.cut(cq.Workplane("YZ").circle(jd / 2).extrude(10).translate((jx - 4, jy, jz)))
    (sx, sy), sz, sw, sh = SD
    shape = shape.cut(cq.Workplane("YZ").rect(sw, sh).extrude(10).translate((sx - 4, sy, sz)))
    (ux, uy), uz, uw, uh = USB
    shape = shape.cut(cq.Workplane("XZ").rect(uw, uh).extrude(-10).edges("|Y").fillet(1.2).translate((ux, uy - 6, uz)))
    (wx, wy), wz, ww, wh = SLIDE
    shape = shape.cut(cq.Workplane("XZ").rect(ww, wh).extrude(-10).translate((wx, wy - 6, wz)))
    return shape

def make_cap(x, y):
    flange = cq.Workplane("XY").circle(CAP_FLANGE / 2).extrude(INNER_TOP - KEY_H - 0.05)
    stem = cq.Workplane("XY").circle(CAP_D / 2).extrude(LID_T + 0.8).translate((0, 0, INNER_TOP - KEY_H - 0.05))
    cap = flange.union(stem).faces(">Z").edges().fillet(0.5)
    return cap.translate((x, y, KEY_H))

def make_acrylic():
    (vx, vy), _, _ = OLED_VIEW
    return cq.Workplane("XY").rect(ACRYLIC[0], ACRYLIC[1]).extrude(ACRYLIC[2]).edges("|Z").fillet(1.0) \
        .translate((vx, vy, INNER_TOP - 0.2))

# ------------------------------------------------------------------ reference models (not printed)
def make_pcb():
    a = cq.Assembly()
    pcb = rrect(PCB_W, PCB_H, PCB_R, PCB_T).translate((0, 0, -PCB_T))
    for x, y in HOLES:
        pcb = pcb.cut(cq.Workplane("XY").circle(1.1).extrude(5).translate((x, y, -3)))
    a.add(pcb, name="PCB", color=cq.Color(0.05, 0.35, 0.15))
    def box(name, kx0, ky0, kx1, ky1, h, col, z0=0.0):
        (x0, y0), (x1, y1) = K(kx0, ky0), K(kx1, ky1)
        a.add(cq.Workplane("XY").box(abs(x1 - x0), abs(y1 - y0), h, centered=(True, True, False))
              .translate(((x0 + x1) / 2, (y0 + y1) / 2, z0)), name=name, color=cq.Color(*col))
    box("XIAO_ESP32C3", 91.25, 102.5, 108.75, 123.5, 1.0, (0.1, 0.1, 0.12))
    box("XIAO_USB_C", 95.5, 117.7, 104.5, 125.0, 3.2, (0.75, 0.75, 0.78), 1.0)
    box("DFPlayer", 118.0, 102.0, 138.0, 122.0, 1.0, (0.1, 0.2, 0.6))
    box("DFPlayer_SD", 132.0, 106.0, 140.3, 118.0, 1.8, (0.75, 0.75, 0.78), 1.0)
    box("OLED_PCB", 61.75, 76.4, 89.05, 104.2, 1.2, (0.1, 0.15, 0.4), 0.5)
    box("OLED_glass", 62.75, 82.0, 88.05, 98.0, 1.4, (0.02, 0.02, 0.03), 1.7)
    box("Jack_PJ320E", 123.2, 77.55, 140.0, 84.75, 5.0, (0.15, 0.15, 0.15))
    for n, (kx, ky) in zip(["SW_VOLUP", "SW_PLAY", "SW_VOLDN", "SW_PREV", "SW_NEXT"], [(104, 81.5), (104, 90), (104, 99.25), (94.5, 90), (113.5, 90)]):
        box(n, kx - 3, ky - 3, kx + 3, ky + 3, 3.5, (0.2, 0.2, 0.2))
        box(n + "_stem", kx - 1.75, ky - 1.75, kx + 1.75, ky + 1.75, KEY_H - 3.5, (0.1, 0.1, 0.1), 3.5)
    box("C4_flat", 128.4, 86.5, 133.6, 91.5, 5.0, (0.2, 0.2, 0.5))
    box("C5_flat", 128.4, 93.5, 133.6, 98.5, 5.0, (0.2, 0.2, 0.5))
    box("C1_flat", 81.5, 111.5, 86.5, 116.5, 5.0, (0.2, 0.2, 0.5))
    box("SS12D00", 65.7, 120.7, 74.3, 124.3, 3.5, (0.3, 0.3, 0.3))
    box("SS12D00_lever", 69.0, 124.3, 71.0, 125.8, 1.5, (0.1, 0.1, 0.1), 1.0)
    for i, (kx, ky) in enumerate([(62.5, 106.5), (62.5, 109.5), (62.5, 112.5), (62.5, 115.5), (72.5, 106.5), (72.5, 112.5),
                   (72.5, 115.5), (119.5, 88), (119.5, 91.5), (119.5, 95)]):
        box(f"R_{i}", kx + 0.6, ky - 1.25, kx + 7.0, ky + 1.25, 2.5, (0.85, 0.75, 0.55))
    (bx, by, bt) = BAT
    a.add(cq.Workplane("XY").box(bx, by, bt, centered=(True, True, False)).translate((0, 0, Z_BAT_TOP - bt)),
          name="LiPo_1200mAh", color=cq.Color(0.7, 0.7, 0.75))
    return a

if __name__ == "__main__":
    import json, os
    os.makedirs("step", exist_ok=True)
    base, lid = wall_cuts(make_base()), wall_cuts(make_lid())
    caps = {n: make_cap(x, y) for n, (x, y) in KEYS.items()}
    acr = make_acrylic(); pcb = make_pcb()
    cq.exporters.export(base, "step/ZemaSlim_Base.step")
    cq.exporters.export(lid, "step/ZemaSlim_Lid.step")
    cq.exporters.export(make_cap(0, 0), "step/ZemaSlim_KeyCap.step")
    cq.exporters.export(acr, "step/ZemaSlim_Window_acrylic.step")
    pcb.save("step/ZemaSlim_PCB_reference.step")
    asm = cq.Assembly(name="ZemaSlim")
    asm.add(base, name="Base", color=cq.Color(0.85, 0.85, 0.82))
    asm.add(lid, name="Lid", color=cq.Color(0.95, 0.55, 0.15))
    for n, c in caps.items(): asm.add(c, name="Cap_" + n.replace("+", "P").replace("-", "M"), color=cq.Color(0.15, 0.15, 0.17))
    asm.add(acr, name="Window", color=cq.Color(0.8, 0.9, 1.0, 0.4))
    asm.add(pcb, name="PCB_ref")
    asm.save("step/ZemaSlim_Assembly_reference.step")
    # laser file for the window
    cq.exporters.export(cq.Workplane("XY").rect(ACRYLIC[0], ACRYLIC[1]).extrude(1).edges("|Z").fillet(1.0).faces("<Z"),
                        "step/ZemaSlim_Window_1mm_acrylic.dxf")
    # interference check: printed parts vs every reference solid
    report = {"outer_mm": [round(OUT_W, 1), round(OUT_H, 1), round(Z_TOP - Z_BOTTOM, 1)], "interferences": []}
    printed = {"Base": base.val(), "Lid": lid.val(), **{"Cap_" + n: c.val() for n, c in caps.items()}, "Window": acr.val()}
    refs = {ch.name: ch.obj.val() for ch in pcb.children}
    for pn, ps in printed.items():
        for rn, rs in refs.items():
            v = ps.intersect(rs).Volume()
            if v > 0.01: report["interferences"].append([pn, rn, round(v, 3)])
    names = list(printed)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            v = printed[names[i]].intersect(printed[names[j]]).Volume()
            if v > 0.01: report["interferences"].append([names[i], names[j], round(v, 3)])
    json.dump(report, open("step/fit_report.json", "w"), indent=1)
    print(report)
