"""Zema enclosure dimension drawing (for SolidWorks). All mm.
Board origin = top-left corner of PCB outline (KiCad (50,50)). X right, Y down (as on the PCB)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle

# ---------------- design data (from Zema.kicad_pcb, rev A)
BW, BH, BR = 92.0, 72.0, 4.0           # PCB
T_PCB = 1.6
WALL, GAP = 2.0, 1.0                     # wall thickness, PCB-to-wall gap
IW, IH = BW + 2 * GAP, BH + 2 * GAP      # inner cavity
OW, OH = IW + 2 * WALL, IH + 2 * WALL    # outer
BELOW = 22.0     # floor-to-PCB-bottom: 18650 holder ~20.5 + 1.5 margin (BT1 is on the bottom side)
ABOVE = 11.0     # PCB-top to lid-inside: EC11 body ~7, 220uF caps 5.4, lid OLED 3.5 -> shaft sticks out 7 mm
FLOOR, LID = 2.0, 2.0
OT = FLOOR + BELOW + T_PCB + ABOVE + LID   # overall height

def b(x, y):  # KiCad coords -> board-relative
    return x - 50.0, y - 50.0

holes = {"H1": b(54, 54), "H2": b(54, 106), "H3": b(100, 75), "H4": b(139, 99)}
# lid (top face) openings, board-relative centre + size
top = [
    ("OLED window 31x17", (17.7, 19.5), (31, 17), "rect"),
    ("LED d2", b(86.8, 78), (2, 2), "circ"),
    ("LED d2 ", b(91, 78), (2, 2), "circ"),
    ("Encoder EC11  d7.5", b(91, 110.5), (7.5, 7.5), "circ"),
    ("PREV  d4", b(70.5, 106), (4, 4), "circ"),
    ("NEXT  d4", b(80.5, 106), (4, 4), "circ"),
    ("MODE  d4", b(99, 64.5), (4, 4), "circ"),
    ("RESET d2 (pin)", b(99, 54), (2, 2), "circ"),
]
# wall openings: (wall, name, position along wall from board edge, height of centre above PCB top, w, h)
walls = [
    ("LEFT  (x=0)",    "USB-C 9.6 x 4.0 (r1.5)",  b(54, 64)[1],     1.6, 9.6, 4.0),
    ("RIGHT (x=92)",   "microSD slot 13 x 2.5",   b(135, 81)[1],    0.7, 13.0, 2.5),
    ("BOTTOM (y=72)",  "3.5 mm jack d6.5",        b(132, 115.65)[0], 2.5, 6.5, 6.5),
    ("BOTTOM (y=72)",  "power slide 7 x 3.5",     b(60, 117)[0],    2.0, 7.0, 3.5),
]

fig = plt.figure(figsize=(16.5, 11.7))   # A3 landscape
ax = fig.add_axes([0.03, 0.30, 0.55, 0.65]); ax.set_aspect("equal"); ax.invert_yaxis(); ax.axis("off")
ox, oy = -(GAP + WALL), -(GAP + WALL)     # outer shell origin in board coords
ax.add_patch(FancyBboxPatch((ox, oy), OW, OH, boxstyle=f"round,pad=0,rounding_size={BR+GAP+WALL}", fill=False, lw=1.6))
ax.add_patch(FancyBboxPatch((-GAP, -GAP), IW, IH, boxstyle=f"round,pad=0,rounding_size={BR+GAP}", fill=False, lw=0.8, ls="--"))
ax.add_patch(FancyBboxPatch((0, 0), BW, BH, boxstyle=f"round,pad=0,rounding_size={BR}", fill=False, lw=0.8, ec="green"))
# battery footprint (bottom side) for reference
ax.add_patch(Rectangle((58 - 50, 82.5 - 50), 78, 21, fill=False, ec="0.6", ls=":", lw=0.8))
ax.text(47, 43, "18650 holder (under PCB)", ha="center", fontsize=7, color="0.45")
# lid-mounted display module outline
ax.add_patch(Rectangle((0, 21.5 - 16.75), 35.4, 33.5, fill=False, ec="tab:purple", ls="-.", lw=0.9))
ax.text(17.7, 35.2, "OLED module 35.4x33.5\non LID (4x M2), cable to J2", ha="center", fontsize=6.5, color="tab:purple")
# antenna keep-out
ax.add_patch(Rectangle((BW - 1, 3), GAP + WALL + 1, 19, fc="none", ec="red", hatch="//", lw=0.6))
ax.text(BW + 4.5, 12, "ESP32 antenna:\nno metal, no screws\nwithin 10 mm", fontsize=6.5, color="red", va="center")
for n, (x, y) in holes.items():
    ax.add_patch(Circle((x, y), 1.35, fill=False, lw=1)); ax.add_patch(Circle((x, y), 2.75, fill=False, lw=0.5, ls=":"))
    ax.text(x + 3.2, y - 1.8, f"{n} M2.5\n({x:.1f}, {y:.1f})", fontsize=6.5)
for name, (x, y), (w, h), kind in top:
    if kind == "circ":
        ax.add_patch(Circle((x, y), w / 2, fill=False, lw=1.1, ec="tab:blue"))
    else:
        ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fill=False, lw=1.1, ec="tab:blue"))
    if name.startswith("LED"):
        if name == "LED d2": ax.text(x + 2, y - 2.5, "charge LEDs d2", ha="center", fontsize=6.5, color="tab:blue")
        continue
    ax.text(x, y + h / 2 + 2.6, f"{name}\n({x:.1f}, {y:.1f})", ha="center", fontsize=6.5, color="tab:blue")
# wall cut marks
ax.add_patch(Rectangle((ox - 0.5, walls[0][2] - 4.8), WALL + 0.5, 9.6, fc="tab:orange", ec="none"))
ax.add_patch(Rectangle((BW + GAP - 0.2, walls[1][2] - 6.5), WALL + 0.7, 13, fc="tab:orange", ec="none"))
ax.add_patch(Rectangle((walls[2][2] - 3.25, BH + GAP - 0.2), 6.5, WALL + 0.7, fc="tab:orange", ec="none"))
ax.text(ox - 1, walls[0][2], "USB-C ", ha="right", va="center", fontsize=7, color="tab:orange")
ax.text(BW + GAP + WALL + 1, walls[1][2], " microSD", ha="left", va="center", fontsize=7, color="tab:orange")
ax.text(walls[2][2], BH + GAP + WALL + 2.5, "3.5 mm jack", ha="center", fontsize=7, color="tab:orange")
ax.add_patch(Rectangle((walls[3][2] - 3.5, BH + GAP - 0.2), 7, WALL + 0.7, fc="tab:orange", ec="none"))
ax.text(walls[3][2], BH + GAP + WALL + 2.5, "power slide", ha="center", fontsize=7, color="tab:orange")
# overall dims
def dim(x1, y1, x2, y2, txt, off=(0, 0)):
    ax.annotate("", (x1, y1), (x2, y2), arrowprops=dict(arrowstyle="<->", lw=0.7))
    ax.text((x1 + x2) / 2 + off[0], (y1 + y2) / 2 + off[1], txt, ha="center", va="center", fontsize=8,
            bbox=dict(fc="white", ec="none", pad=0.5))
dim(ox, oy - 4, ox + OW, oy - 4, f"{OW:.0f} outer")
dim(0, BH + 8.5, BW, BH + 8.5, f"{BW:.0f} PCB")
dim(ox - 6, oy, ox - 6, oy + OH, f"{OH:.0f}\nouter", off=(-3, 0))
dim(BW + 12, 0, BW + 12, BH, f"{BH:.0f}\nPCB", off=(3, 0))
ax.set_xlim(ox - 16, OW + 18); ax.set_ylim(OH + 10, oy - 9)
ax.set_title("TOP VIEW (lid side). Origin (0,0) = PCB top-left corner. Units mm.", fontsize=10, loc="left")

# ---------------- side section
s = fig.add_axes([0.03, 0.04, 0.55, 0.22]); s.set_aspect("equal"); s.axis("off")
s.add_patch(Rectangle((0, 0), OW, OT, fill=False, lw=1.4))
s.add_patch(Rectangle((WALL, FLOOR), IW, OT - FLOOR - LID, fill=False, lw=0.6, ls="--"))
pcb_z = FLOOR + BELOW
s.add_patch(Rectangle((WALL + GAP, pcb_z), BW, T_PCB, fc="green", alpha=0.5))
s.add_patch(Rectangle((WALL + GAP + 8, FLOOR + 0.8), 78, 20.5, fill=False, ec="0.5", ls=":"))
s.text(WALL + GAP + 47, FLOOR + 11, "18650 + holder (~20.5)", ha="center", fontsize=7, color="0.4")
for z, t in [(0, "0"), (FLOOR, f"{FLOOR:.0f} floor"), (pcb_z, f"{pcb_z:.1f} PCB bottom"),
             (pcb_z + T_PCB, f"{pcb_z+T_PCB:.1f} PCB top"), (OT - LID, f"{OT-LID:.1f} lid inside"), (OT, f"{OT:.1f} overall")]:
    s.plot([OW, OW + 3], [z, z], lw=0.5, c="k"); s.text(OW + 3.5, z, t, va="center", fontsize=7)
s.add_patch(Rectangle((WALL + GAP + 3, FLOOR), 2, BELOW, fc="0.85", ec="k", lw=0.5))
s.text(WALL + GAP + 6, FLOOR + 3, f"standoff {BELOW:.0f} tall,\nd5, M2.5 heat-set", fontsize=6.5)
s.set_xlim(-3, OW + 40); s.set_ylim(-3, OT + 4)
s.set_title("SECTION (front). Lid and base split at PCB top + 1 mm recommended.", fontsize=10, loc="left")

# ---------------- tables
t = fig.add_axes([0.60, 0.04, 0.38, 0.92]); t.axis("off")
y = 0.98
def line(txt, size=8.5, bold=False):
    global y
    t.text(0, y, txt, fontsize=size, family="monospace", weight="bold" if bold else "normal", va="top"); y -= 0.0195 * size / 8.5
line("ZEMA ENCLOSURE - rev A", 13, True); y -= 0.01
line(f"Outer      {OW:.0f} x {OH:.0f} x {OT:.1f} mm, corner r {BR+GAP+WALL:.0f}")
line(f"Inner      {IW:.0f} x {IH:.0f} mm, wall {WALL:.0f}, floor/lid {FLOOR:.0f}")
line(f"PCB        {BW:.0f} x {BH:.0f} x {T_PCB} mm, r {BR:.0f}, gap to wall {GAP:.0f}")
line("Material   PETG / PLA print, or laser-cut acrylic stack"); y -= 0.012
line("MOUNTING HOLES (board-relative, M2.5)", 9.5, True)
for n, (x, yy) in holes.items(): line(f"  {n}   X {x:6.1f}   Y {yy:6.1f}")
y -= 0.012
line("LID OPENINGS (centre X, Y | size)", 9.5, True)
for name, (x, yy), (w, h), k in top: line(f"  {name:22s} {x:5.1f} {yy:5.1f}")
y -= 0.012
line("WALL OPENINGS", 9.5, True)
line("  wall           opening                along  z*")
for wname, n, along, z, w, h in walls: line(f"  {wname:14s} {n:22s} {along:5.1f} {z:4.1f}")
line("  * centre height above PCB TOP surface", 7.5)
y -= 0.012
line("PART HEIGHTS TO VERIFY WITH CALIPERS", 9.5, True)
for r in ["  18650 in BH-18650-PC holder   ~20.5 (bottom)",
          "  OLED 1.3\" module (lid-mounted) 3.5 thick",
          "  EC11E H20 encoder  shaft top 20 -> 7 above lid",
          "  6x6 tact switch                5.0 -> printed cap",
          "  SJ1-3525N jack                 5.0 body",
          "  TYPE-C-31-M-12                 3.3 shell",
          "  OS102011MA1Q (right-angle)     lever centre ~2.0"]: line(r)
y -= 0.012
line("NOTES", 9.5, True)
for r in ["1  Model the PCB as a 92x72x1.6 body first,",
          "   then sketch every cut from this table.",
          "2  Open MidPlane cuts on walls, 0.3 mm extra",
          "   clearance per side for print shrink.",
          "3  Button caps: print 3.5 mm stems through d4",
          "   holes, flange 6 mm inside the lid.",
          "4  No metal near the antenna corner (red).",
          "5  J2/J3: fit RIGHT-ANGLE headers; 4-wire",
          "   cable (8 for TFT) up to the lid display.",
          "6  Fit check with the real board before final."]: line(r)
fig.savefig("Zema_enclosure_drawing.pdf"); fig.savefig("Zema_enclosure_drawing.png", dpi=110)
print(OW, OH, OT)
