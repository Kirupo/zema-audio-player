"""Zema enclosure rev A - parametric CAD (CadQuery). Every part shares one coordinate system:
   origin = PCB top-left corner on the PCB TOP surface; +X right, +Y towards the board's top edge
   (KiCad y is flipped: Y = -y_board), +Z up (lid side). So every STEP can be inserted at the
   assembly origin and lands in the right place.
Outputs (step/): Zema_Base, Zema_Lid, Zema_ButtonCap, Zema_Knob, Zema_OLED_module, Zema_PCB_rev_A (sub-assembly),
                 Zema_Assembly_reference.step, fit report.
"""
import math, sys, json
import cadquery as cq

# ------------------------------------------------------------------ parameters (mm)
BW, BH, BR, T = 92.0, 72.0, 4.0, 1.6          # PCB
GAP, WALL = 1.0, 2.0                           # PCB edge to wall, wall thickness
FLOOR, LID = 2.0, 2.0
BELOW = 22.0                                   # floor top to PCB bottom (18650 holder 20.6 + margin)
ABOVE = 11.0                                   # PCB top to lid ceiling
SPLIT = 1.0                                    # base/lid joint height above PCB top
STEP_H = 1.0                                   # lap-joint step height
CORNER = BR + GAP + WALL                       # outer corner radius
# antenna bump on the right wall (ESP32 antenna overhangs the board by 6.25 mm)
ANT_Y0, ANT_Y1, ANT_X = 2.5, 22.5, 99.0        # board-rel y range, cavity x
Z_FLOOR = -(T + BELOW + FLOOR)                 # base underside
Z_CEIL, Z_TOP = ABOVE, ABOVE + LID

# board-relative positions (from Zema.kicad_pcb, board origin at KiCad (95,55))
HOLES = {"H1": (4, 4), "H2": (4, 56), "H3": (50, 25), "H4": (89, 49)}
BTN = {"PREV": (23.75, 58.25), "NEXT": (33.75, 58.25), "MODE": (52.25, 16.75)}
RESET = (52.25, 6.25)
ENC = (48.5, 63.0)
LEDS = [(36.8, 28.0), (41.0, 28.0)]
OLED = dict(x0=0.0, y0=7.5, w=35.4, h=33.5, t=3.4)          # module outline, board-rel, lid-mounted
OLED_WIN = (30.5, 16.0)                                     # glass window, centred on module
USB = dict(y=14.0, w=9.6, h=4.0, z=1.6)                     # left wall
SD = dict(y=31.0, w=13.0, h=2.6, z=0.7)                     # right wall
JACK = dict(x=82.0, d=6.5, z=2.5)                           # bottom wall
SLIDE = dict(x=12.0, w=7.0, h=3.6, z=2.0)                   # bottom wall
INSERT_D, INSERT_L = 3.3, 5.0                               # M2.5 heat-set insert pilot
STANDOFF_D, BOSS_D = 6.0, 6.0
SCREW_CLEAR, CB_D, CB_H = 2.8, 5.2, 1.8                     # M2.5 x 20 pan head from the lid top

Y = lambda yb: -yb                                          # board-rel y -> model Y

# ------------------------------------------------------------------ helpers
def rrect(x0, y0, x1, y1, r, z0, z1):
    """rounded box between board-rel corners (y down) and model z0..z1"""
    w, h = x1 - x0, y1 - y0
    return (cq.Workplane("XY").workplane(offset=z0).center((x0 + x1) / 2, Y((y0 + y1) / 2))
            .rect(w, h).extrude(z1 - z0).edges("|Z").fillet(r))

def cyl(x, yb, d, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).center(x, Y(yb)).circle(d / 2).extrude(z1 - z0)

def box(x0, y0, x1, y1, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).center((x0 + x1) / 2, Y((y0 + y1) / 2)).rect(x1 - x0, y1 - y0).extrude(z1 - z0)

def slot_x(yb, w, h, zc, x0, x1, r):      # opening through a wall normal to X
    return (cq.Workplane("YZ").workplane(offset=x0).center(Y(yb), zc).rect(w, h).extrude(x1 - x0)
            .edges("|X").fillet(r))

def slot_y(xb, w, h, zc, y0b, y1b, r):    # opening through a wall normal to Y (board-rel y0<y1)
    s = cq.Workplane("XZ").workplane(offset=-Y(y0b)).center(xb, zc).rect(w, h).extrude(y1b - y0b)
    return s.edges("|Y").fillet(r) if r else s

def hole_y(xb, d, zc, y0b, y1b):
    return cq.Workplane("XZ").workplane(offset=-Y(y0b)).center(xb, zc).circle(d / 2).extrude(y1b - y0b)

# outer / inner shells (board-rel coordinates)
OX0, OY0, OX1, OY1 = -GAP - WALL, -GAP - WALL, BW + GAP + WALL, BH + GAP + WALL
IX0, IY0, IX1, IY1 = -GAP, -GAP, BW + GAP, BH + GAP

def shell_solid(z0, z1, grow=0.0):
    s = rrect(OX0 - grow, OY0 - grow, OX1 + grow, OY1 + grow, CORNER + grow, z0, z1)
    bump = rrect(BW, ANT_Y0 - WALL - grow, ANT_X + WALL + grow, ANT_Y1 + WALL + grow, 2.0 + grow, z0, z1)
    return s.union(bump)

def cavity(z0, z1, shrink=0.0):
    c = rrect(IX0 + shrink, IY0 + shrink, IX1 - shrink, IY1 - shrink, BR + GAP - shrink, z0, z1)
    bump = box(BW - 1.0, ANT_Y0 + shrink, ANT_X - shrink, ANT_Y1 - shrink, z0, z1)
    return c.union(bump)

def wall_openings():
    cuts = [
        slot_x(USB["y"], USB["w"], USB["h"], USB["z"], OX0 - 1, IX0 + 0.5, 1.5),
        slot_x(SD["y"], SD["w"], SD["h"], SD["z"], IX1 - 0.5, OX1 + 1, 1.0),
        hole_y(JACK["x"], JACK["d"], JACK["z"], IY1 - 0.5, OY1 + 1),
        slot_y(SLIDE["x"], SLIDE["w"], SLIDE["h"], SLIDE["z"], IY1 - 0.5, OY1 + 1, 1.0),
    ]
    # microSD finger notch below the card slot
    cuts.append(cq.Workplane("YZ").workplane(offset=OX1 - 0.8).center(Y(SD["y"]), SD["z"] - 1.2)
                .ellipse(6.0, 2.2).extrude(2.0))
    return cuts

# ------------------------------------------------------------------ BASE
def make_base():
    zj = T * 0 + SPLIT                       # joint level
    b = shell_solid(Z_FLOOR, zj + STEP_H).cut(cavity(Z_FLOOR + FLOOR, zj + STEP_H + 1))
    # lap joint: inner half of the wall stops at zj, outer half rises to zj + STEP_H
    lap = cavity(zj, zj + STEP_H + 1, shrink=-WALL / 2)
    b = b.cut(lap)
    for x, yb in HOLES.values():             # standoffs with heat-set pilot
        so = cyl(x, yb, STANDOFF_D, Z_FLOOR + FLOOR - 0.01, -T).cut(cyl(x, yb, INSERT_D, -T - INSERT_L, -T + 0.01))
        b = b.union(so)
    for c in wall_openings(): b = b.cut(c)
    # four rubber-foot recesses (8 mm x 0.5 mm) on the underside
    for x, yb in [(8, 8), (84, 8), (8, 64), (84, 64)]:
        b = b.cut(cyl(x, yb, 8.4, Z_FLOOR - 0.01, Z_FLOOR + 0.5))
    return b

# ------------------------------------------------------------------ LID
def make_lid():
    zj = SPLIT
    l = shell_solid(zj + STEP_H, Z_TOP).cut(cavity(zj - 1, Z_CEIL))
    # lap joint: inner half of the lid wall reaches down to zj
    ring = cavity(zj, zj + STEP_H + 0.01, shrink=-WALL / 2 + 0.15).cut(cavity(zj - 0.1, zj + STEP_H + 0.1))
    l = l.union(ring)
    # screw bosses down to the PCB top, clamping the board on the base standoffs
    for x, yb in HOLES.values():
        l = l.union(cyl(x, yb, BOSS_D, 0.0, Z_CEIL + 0.01))
        l = l.cut(cyl(x, yb, SCREW_CLEAR, -0.1, Z_TOP + 0.1)).cut(cyl(x, yb, CB_D, Z_TOP - CB_H, Z_TOP + 0.1))
    # OLED pocket (1.0 mm deep into the ceiling, 0.3 mm clearance) + glass window
    o = OLED
    l = l.cut(box(o["x0"] - 0.3, o["y0"] - 0.3, o["x0"] + o["w"] + 0.3, o["y0"] + o["h"] + 0.3, Z_CEIL - 0.01, Z_CEIL + 1.0))
    cx, cy = o["x0"] + o["w"] / 2, o["y0"] + o["h"] / 2
    l = l.cut(rrect(cx - OLED_WIN[0] / 2, cy - OLED_WIN[1] / 2, cx + OLED_WIN[0] / 2, cy + OLED_WIN[1] / 2, 1.0, Z_CEIL, Z_TOP + 0.1))
    # buttons, reset pin, encoder bushing, LED light holes
    for x, yb in BTN.values(): l = l.cut(cyl(x, yb, 4.4, Z_CEIL - 1, Z_TOP + 0.1))
    l = l.cut(cyl(*RESET, 2.0, Z_CEIL - 1, Z_TOP + 0.1))
    l = l.cut(cyl(*ENC, 7.4, Z_CEIL - 1, Z_TOP + 0.1))
    for x, yb in LEDS: l = l.cut(cyl(x, yb, 2.0, Z_CEIL - 1, Z_TOP + 0.1))
    for c in wall_openings(): l = l.cut(c)
    return l

# ------------------------------------------------------------------ small parts (modelled in place)
def make_cap(x=0.0, yb=0.0):
    z_sw = 5.0                                         # 6x6x5 tact switch top
    stem = cyl(x, yb, 4.0, z_sw, Z_TOP + 1.5)
    flange = cyl(x, yb, 7.0, Z_CEIL - 1.0, Z_CEIL - 0.2)
    return stem.union(flange).faces(">Z").edges().fillet(0.6)

def make_knob():
    x, yb = ENC
    k = cyl(x, yb, 15.0, Z_TOP + 1.0, Z_TOP + 11.0).faces(">Z").edges().fillet(1.5)
    # 6 mm D shaft, flat at 4.5 mm, 6.5 mm deep
    d = cyl(x, yb, 6.1, Z_TOP + 0.9, Z_TOP + 1.0 + 6.5).cut(box(x - 4, yb - 4, x + 4, yb - 1.55, Z_TOP, Z_TOP + 8))
    k = k.cut(d)
    for i in range(24):                                # grip flutes
        a = 2 * math.pi * i / 24
        k = k.cut(cyl(x + 7.6 * math.cos(a), yb + 7.6 * math.sin(a), 1.2, Z_TOP + 2.5, Z_TOP + 11.1))
    return k

def make_oled():
    o = OLED; z1 = Z_CEIL + 1.0                       # glass up against the pocket floor
    pcb = box(o["x0"], o["y0"], o["x0"] + o["w"], o["y0"] + o["h"], z1 - o["t"], z1 - o["t"] + 1.2)
    cx, cy = o["x0"] + o["w"] / 2, o["y0"] + o["h"] / 2
    glass = box(cx - 17.0, cy - 9.5, cx + 17.0, cy + 9.5, z1 - o["t"] + 1.2, z1)
    return pcb, glass

# ------------------------------------------------------------------ PCB rev A (simplified 3D from the board file)
def make_pcb():
    asm = cq.Assembly(name="Zema_PCB_rev_A")
    board = rrect(0, 0, BW, BH, BR, -T, 0)
    for x, yb in HOLES.values(): board = board.cut(cyl(x, yb, 2.7, -T - 1, 1))
    asm.add(board, name="PCB_board", color=cq.Color(0.05, 0.35, 0.15))
    parts = []   # name, solid, colour
    dark, metal, white, black = cq.Color(0.15, 0.15, 0.15), cq.Color(0.75, 0.75, 0.78), cq.Color(0.9, 0.9, 0.9), cq.Color(0.05, 0.05, 0.05)
    # ESP32-WROOM-32E: 18 x 25.5 x 3.1, rotated, antenna pointing +x past the board edge
    parts += [("U6_ESP32", box(85.5 - 12.75, 12.5 - 9, 85.5 + 12.75, 12.5 + 9, 0, 3.1), metal)]
    parts += [("J1_USB_C", box(0.35, 14 - 4.47, 7.65, 14 + 4.47, 0, 3.26), metal)]
    parts += [("J4_microSD", box(79.3, 31 - 5.95, 94.7, 31 + 6.0, 0, 1.28), metal)]
    parts += [("J5_jack", box(82 - 3, 65.65 - 7.7, 82 + 3, 65.65 + 6.3, 0, 5.0), black)]
    parts += [("SW1_slide", box(12 - 4.3, 67 - 2.2, 12 + 4.3, 67 + 3.5, 0, 3.6), dark),
              ("SW1_lever", box(12 - 1.0, 67 + 3.5, 12 + 1.0, 67 + 6.2, 1.2, 2.8), black)]
    for n, (x, yb) in BTN.items():
        parts += [(f"SW_{n}", box(x - 3, yb - 3, x + 3, yb + 3, 0, 3.5), dark), (f"SW_{n}_act", cyl(x, yb, 3.5, 3.5, 5.0), black)]
    parts += [("SW2_RESET", box(RESET[0] - 3, RESET[1] - 3, RESET[0] + 3, RESET[1] + 3, 0, 3.5), dark),
              ("SW2_act", cyl(*RESET, 3.5, 3.5, 5.0), black)]
    ex, ey = ENC
    parts += [("SW4_EC11_body", box(ex - 6.2, ey - 6.7, ex + 6.2, ey + 6.7, 0, 6.5), metal),
              ("SW4_bushing", cyl(ex, ey, 7.0, 6.5, 13.5), metal), ("SW4_shaft", cyl(ex, ey, 6.0, 13.5, 20.0).cut(box(ex - 4, ey - 4, ex + 4, ey - 1.5, 13.0, 21.0)), metal)]
    for ref, x, yb in [("C30", 71.5, 60.0), ("C31", 64.0, 68.5)]:
        parts += [(ref, cyl(x, yb, 6.3, 0, 5.8), cq.Color(0.2, 0.25, 0.6))]
    parts += [("J2_hdr", box(40.5 - 1.27, 3.5 - 1.27, 40.5 + 1.27, 11.12 + 1.27, 0, 2.5), black)]
    for ref, x, yb, w, h, z in [("U1", 19, 13, 6, 10, 1.75), ("U2", 15, 33.5, 6, 5, 1.75), ("U7", 56, 48, 6.4, 6.5, 1.2),
                                ("U8", 63, 60, 6, 5, 1.75), ("Q3", 26.5, 45, 6.4, 3, 1.2), ("F1", 12, 26, 3.2, 4.5, 1.6),
                                ("D3", 35, 36, 4.6, 3, 2.3)]:
        parts += [(ref, box(x - w / 2, yb - h / 2, x + w / 2, yb + h / 2, 0, z), black)]
    for i, (x, yb) in enumerate(LEDS): parts += [(f"D{i+1}_LED", box(x - 1, yb - 0.6, x + 1, yb + 0.6, 0, 0.8), cq.Color(0.9, 0.3, 0.2))]
    # bottom side: BH-18650-PC holder + cell
    hx0, hx1, hy0, hy1 = 8.05, 85.75, 32.55, 53.45
    holder = box(hx0, hy0, hx1, hy1, -T - 20.6, -T).cut(box(hx0 + 3, hy0 + 1.5, hx1 - 3, hy1 - 1.5, -T - 21, -T - 2.0))
    cell = (cq.Workplane("YZ").workplane(offset=hx0 + 6.5).center(Y((hy0 + hy1) / 2), -T - 11.0).circle(9.25).extrude(65.0))
    parts += [("BT1_holder", holder, black), ("BT1_18650", cell, cq.Color(0.1, 0.4, 0.8))]
    for n, s, c in parts: asm.add(s, name=n, color=c)
    return asm, [s for _, s, _ in parts] + [board]

# ------------------------------------------------------------------ build, export, fit check
if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "step"
    import os; os.makedirs(out, exist_ok=True)
    base, lid, knob = make_base(), make_lid(), make_knob()
    cap = make_cap(*BTN["PREV"])
    oled_pcb, oled_glass = make_oled()
    pcb_asm, pcb_solids = make_pcb()

    def exp(wp, name): cq.exporters.export(wp, f"{out}/{name}.step")
    exp(base, "Zema_Base"); exp(lid, "Zema_Lid"); exp(knob, "Zema_Knob")
    # cap exported once (at the PREV position); the assembly instances it 3x
    exp(cap, "Zema_ButtonCap")
    oled = cq.Assembly(name="Zema_OLED_module"); oled.add(oled_pcb, name="oled_pcb", color=cq.Color(0.1, 0.2, 0.6)); oled.add(oled_glass, name="glass", color=cq.Color(0.05, 0.05, 0.05))
    oled.save(f"{out}/Zema_OLED_module.step")
    pcb_asm.save(f"{out}/Zema_PCB_rev_A.step")

    full = cq.Assembly(name="Zema_Assembly_reference")
    full.add(base, name="Base", color=cq.Color(0.85, 0.85, 0.82, 1))
    full.add(lid, name="Lid", color=cq.Color(0.95, 0.55, 0.15, 0.6))
    for n, (x, yb) in BTN.items():
        full.add(cap, name=f"Cap_{n}", loc=cq.Location((x - BTN["PREV"][0], Y(yb) - Y(BTN["PREV"][1]), 0)), color=cq.Color(0.2, 0.2, 0.2))
    full.add(knob, name="Knob", color=cq.Color(0.2, 0.2, 0.2))
    full.add(oled, name="OLED")
    full.add(pcb_asm, name="PCB")
    full.save(f"{out}/Zema_Assembly_reference.step")

    # interference check: enclosure parts vs everything on the PCB
    rep = {}
    others = {"Base": base.val(), "Lid": lid.val(), "Knob": knob.val(), "OLED": oled_pcb.union(oled_glass).val()}
    for n, (x, yb) in BTN.items(): others[f"Cap_{n}"] = make_cap(x, yb).val()
    for a, sa in others.items():
        for i, sb in enumerate(pcb_solids):
            v = sa.intersect(sb.val() if hasattr(sb, "val") else sb).Volume()
            if v > 0.01: rep[f"{a} x pcb_part_{i}"] = round(v, 3)
    names = list(others)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            v = others[names[i]].intersect(others[names[j]]).Volume()
            if v > 0.01: rep[f"{names[i]} x {names[j]}"] = round(v, 3)
    bb = base.val().BoundingBox().add(lid.val().BoundingBox())
    info = dict(outer_mm=[round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)],
                base_volume_cm3=round(base.val().Volume() / 1000, 1), lid_volume_cm3=round(lid.val().Volume() / 1000, 1),
                interferences=rep)
    json.dump(info, open(f"{out}/fit_report.json", "w"), indent=1)
    print(json.dumps(info, indent=1))
