# Zema Slim: enclosure parts and assembly

| File (`cad/step/`) | Make it with | Notes |
|---|---|---|
| `ZemaSlim_Base.step` | 3D print, PETG or PLA, 0.2 mm layers, 3 walls, print floor-down | Tray: battery fence, PCB ledge, 4 screw bosses with head recesses underneath |
| `ZemaSlim_Lid.step` | 3D print, top face down (smooth top), no supports | Window pocket, 5 key holes, 4 pilot bosses, engraved name |
| `ZemaSlim_KeyCap.step` | 3D print × 5 (+2 spare), flange down | One part for all five keys |
| `ZemaSlim_Window_acrylic.step` / `cad/laser/ZemaSlim_Window_1mm_acrylic.dxf` | CO2 laser, 1 mm clear acrylic, keep the paper on while cutting | Glued into the lid pocket from inside |
| `ZemaSlim_PCB_reference.step` | not made | Board, modules and battery as boxes, for fit checks |
| `ZemaSlim_Assembly_reference.step` | not made | Everything in place: open it to see how the parts go together |

`fit_report.json`: 0 interferences between printed parts and the board/parts envelope. All dimensions are
parameters at the top of `source/zema_slim_cad.py`. Measure your OLED's visible area and the tact switch height,
change `OLED_VIEW` or `KEY_H`, and rerun the script to regenerate every STEP.

## Making the SolidWorks assembly (optional, for your CAD practice)

1. Open each part STEP in SolidWorks (File → Open → STEP, "Import as part"). Save as `.SLDPRT`.
2. New assembly → insert `ZemaSlim_Base` and fix it at the origin.
3. Insert `ZemaSlim_PCB_reference` (as a part). Mates: PCB bottom face coincident with the ledge top; two hole axes
   concentric with two base bosses.
4. Insert `ZemaSlim_Lid`. Mates: lid skirt bottom coincident with the base rim top; two boss axes concentric with the base bosses.
5. Insert the key cap 5 times. Mates: cap axis concentric with each lid hole; flange top coincident with the lid inside face.
6. Insert the acrylic window: face coincident with the pocket bottom, centred with two width/height mates.
7. Tools → Evaluate → Interference Detection should report none. Compare with `ZemaSlim_Assembly_reference.step`.

Video: https://www.youtube.com/results?search_query=solidworks+assembly+mates+tutorial+import+step

## Build order

1. Solder the PCB in this order, lowest parts first: resistors (flat), 100 nF caps, the three 100 µF caps **bent flat**
   onto the board (leads 2 mm, body lying down), slide switch, tact switches, jack.
2. Modules: cut the header pins so each module sits **flush** on the board (no black plastic spacer):
   XIAO (USB-C at the bottom edge), DFPlayer (card slot at the right edge), OLED (header at the top edge).
   Short flying leads from the XIAO's back BAT+ / BAT- pads to the two holes beside it.
3. Trim every lead on the underside to ≤ 1 mm. A strip of kapton or foam tape over the underside.
4. Battery: LiPo leads into J1 (+ to the square pad side marked on the board), battery into the base fence on foam tape.
5. PCB into the base, lid on, caps first into the lid holes (flange inside), 4 × M2 × 12 from below.
6. Glue the acrylic window into the lid pocket from inside with a thin bead of clear glue (no CA: it fogs acrylic).
