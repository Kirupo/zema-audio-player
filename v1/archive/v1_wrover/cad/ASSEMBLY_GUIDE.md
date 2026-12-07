# Zema enclosure rev A: parts and SolidWorks assembly guide

All parts are modelled in **one shared coordinate system** (origin = PCB top-left corner on the PCB top
surface, +Z towards the lid). Every file therefore drops into the right place, and the mates below then make the
assembly properly constrained. The PCB is generated from `pcb/kicad/Zema.kicad_pcb`: board, holes and every tall
part at its real position and height. The 18650 holder and cell are on the underside.

## Files (`cad/step/`)

| File | What | Opens in SolidWorks as | Qty |
|---|---|---|---|
| `Zema_Base.step` | Bottom shell: 4 standoffs (M2.5 heat-set pilots), USB-C / microSD / jack / power-slide openings, antenna bump, foot recesses | Part | 1 |
| `Zema_Lid.step` | Top shell: OLED pocket + window, button / reset / encoder / LED holes, 4 screw bosses that clamp the PCB | Part | 1 |
| `Zema_ButtonCap.step` | Button cap (stem Ø4, retaining flange Ø7) | Part | 3 (PREV, NEXT, MODE) |
| `Zema_Knob.step` | Encoder knob Ø15, 6 mm D-shaft | Part | 1 |
| `Zema_OLED_module.step` | 1.3" SH1106 module (35.4 × 33.5) | Assembly (2 bodies) | 1 |
| `Zema_PCB_rev_A.step` | Zema PCB with parts and battery | Assembly (32 bodies) | 1 |
| `Zema_Assembly_reference.step` | Everything assembled, to compare with your result | Assembly | – |

Size: **104 × 78 × 38.6 mm** (98 mm without the antenna bump). Fit check in code: **0 interferences**.
Hardware: 4 × M2.5 heat-set insert (Ø3.5 × 5), 4 × M2.5 × 20 pan-head screw, 4 × Ø8 rubber feet.

## 1. Import the parts (do this once)

1. File → Open, file type **STEP**. Click **Options…** and tick *Perform full entity check* and *Automatically run
   Import Diagnostics*.
2. Open `Zema_Base.step`. When asked about **FeatureWorks** → **Yes** → *Automatic* → ✓. This rebuilds the
   extrudes, holes and fillets as editable features (you get a feature tree, not a dumb solid).
3. Save as `Zema_Base.SLDPRT`. Repeat for Lid, ButtonCap, Knob.
4. Open `Zema_OLED_module.step` and `Zema_PCB_rev_A.step`: they come in as small assemblies. Save as
   `.SLDASM`. No FeatureWorks needed; they are reference models.

## 2. Build the assembly

New → Assembly. In *Begin Assembly* browse to `Zema_Base.SLDPRT` and click **✓ without clicking in the screen**.
The base's origin lands on the assembly origin and it is **fixed** (f).

| # | Insert | Mates (Mate tool, M) |
|---|---|---|
| 1 | `Zema_PCB_rev_A` | **Concentric**: PCB hole H1 ↔ base standoff H1 pilot hole · **Concentric**: hole H3 ↔ standoff H3 · **Coincident**: PCB bottom face ↔ top face of a standoff |
| 2 | `Zema_Lid` | **Concentric**: lid screw hole H1 ↔ standoff H1 · **Concentric**: lid hole H4 ↔ standoff H4 · **Coincident**: underside of the lid's outer wall ↔ the step face on top of the base wall |
| 3 | `Zema_ButtonCap` ×3 (drag in three times, or Ctrl-drag a copy) | each: **Concentric**: cap stem ↔ its lid hole (PREV, NEXT, MODE) · **Coincident**: cap bottom face ↔ top of the switch actuator under it |
| 4 | `Zema_Knob` | **Concentric**: knob bore ↔ encoder shaft · **Parallel**: knob D-flat ↔ shaft flat · **Distance 1 mm**: knob bottom face ↔ lid top face |
| 5 | `Zema_OLED_module` | **Coincident**: glass top face ↔ floor of the lid's OLED pocket · **Distance 0.3 mm**: module left edge ↔ pocket left wall · **Distance 0.3 mm**: module top edge ↔ pocket top wall |
| 6 | Screws (Design Library → Toolbox → ISO → Bolts and Screws → pan head M2.5 × 20) ×4 | each: **Concentric** with a lid screw hole · **Coincident**: head underside ↔ counterbore floor |

Shortcut if you only want it assembled fast: insert a part, then mate its **Origin ↔ assembly Origin**
(coincident) plus its Front plane ↔ assembly Front plane. It lands exactly where it belongs because of the shared
coordinates. Use the real mates above for the portfolio version, since they show design intent.

## 3. Check it

- **Evaluate → Interference Detection** → Calculate. Expected: none. Coincident contacts (cap on switch, PCB on
  standoffs) show only if *Treat coincidence as interference* is ticked.
- **Evaluate → Measure**: lid top to knob bottom = 1.0 mm; cap top 1.5 mm above the lid.
- Rotate the knob with *Move Component*. It should turn freely around the shaft axis.

## 4. Exploded view and drawing (for the CV)

1. ConfigurationManager → right-click the configuration → **New Exploded View**. Steps: knob +Z 50 · caps +Z 40 ·
   lid +Z 30 · OLED +Z 20 (moves with the lid) · PCB +Z 12. Add explode lines with *Smart Explode Lines*.
2. File → Make Drawing from Assembly → A3. Front / Top / Right views + an isometric of the exploded configuration.
   Insert → Tables → **Bill of Materials** and **Auto Balloon** on the exploded view.
3. Detail views worth adding: lid section through a screw boss (shows the PCB clamp), and the USB-C opening.

## 5. Printing (PETG, 0.2 mm layers)

| Part | Orientation | Notes |
|---|---|---|
| Base | Upright, floor on the bed | No supports, except a little under the USB-C and jack openings (tree supports) |
| Lid | Upside down, top face on the bed | No supports; the window and holes print clean |
| Button caps | Flange down | 0.12 mm layers |
| Knob | Top face down | |

Heat-set inserts go into the standoff pilots with a soldering iron at 220 °C. The PCB is clamped between the lid
bosses and the base standoffs by the 4 screws: no separate PCB screws.

## Before printing, check against your real parts

- 18650 holder height (model: 20.6 mm). If yours is taller, raise `BELOW` in `zema_cad.py`.
- Tact switch height (model: 5.0 mm to the actuator top): sets the cap length.
- EC11 shaft: 20 mm from the PCB, 6 mm D-shaft.
- OLED module size and glass position, for the window. Leave **J3 (TFT header) unfitted** when using the OLED: it
  sits right at the module edge.

## YouTube

- Import STEP + FeatureWorks: https://www.youtube.com/results?search_query=solidworks+featureworks+step+import
- Assembly mates basics: https://www.youtube.com/results?search_query=solidworks+assembly+mates+concentric+coincident
- Exploded view + BOM drawing: https://www.youtube.com/results?search_query=solidworks+exploded+view+drawing+bom+balloons
- Heat-set inserts in 3D prints: https://www.youtube.com/results?search_query=heat+set+inserts+3d+printing
