import sys, vtk
sys.path.insert(0, __import__('os').path.dirname(__file__))
import cadquery as cq
import zema_cad as z

def poly(shape, tol=0.08):
    vs, tris = shape.tessellate(tol, 0.3)
    pts = vtk.vtkPoints(); [pts.InsertNextPoint(v.x, v.y, v.z) for v in vs]
    cells = vtk.vtkCellArray()
    for t in tris:
        c = vtk.vtkTriangle(); [c.GetPointIds().SetId(i, t[i]) for i in range(3)]; cells.InsertNextCell(c)
    p = vtk.vtkPolyData(); p.SetPoints(pts); p.SetPolys(cells)
    n = vtk.vtkPolyDataNormals(); n.SetInputData(p); n.SetFeatureAngle(35); n.Update()
    return n.GetOutput()

def actor(shape, rgb, op=1.0, dz=0.0, dx=0.0):
    m = vtk.vtkPolyDataMapper(); m.SetInputData(poly(shape))
    a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*rgb); a.GetProperty().SetOpacity(op)
    a.GetProperty().SetSpecular(0.2); a.SetPosition(dx, 0, dz); return a

def scene(items, fname, cam, size=(1400, 1000), clip=None):
    ren = vtk.vtkRenderer(); ren.SetBackground(1, 1, 1); ren.SetBackground2(0.88, 0.9, 0.94); ren.GradientBackgroundOn()
    for shp, rgb, op, dz in items:
        if clip is not None:
            shp = shp.intersect(clip)
            if shp.Volume() < 1e-6: continue
        ren.AddActor(actor(shp, rgb, op, dz))
    win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren); win.SetSize(*size)
    c = ren.GetActiveCamera(); c.SetFocalPoint(*cam[0]); c.SetPosition(*cam[1]); c.SetViewUp(0, 0, 1)
    ren.ResetCamera(); c.Zoom(cam[2]); ren.ResetCameraClippingRange()
    win.Render()
    w2i = vtk.vtkWindowToImageFilter(); w2i.SetInput(win); w2i.Update()
    wr = vtk.vtkPNGWriter(); wr.SetFileName(fname); wr.SetInputConnection(w2i.GetOutputPort()); wr.Write()

base, lid, knob = z.make_base().val(), z.make_lid().val(), z.make_knob().val()
caps = [z.make_cap(x, yb).val() for x, yb in z.BTN.values()]
op, og = z.make_oled(); oled = op.union(og).val()
asm, solids = z.make_pcb()
pcb_items = []
for ch in asm.children:
    col = ch.color.toTuple()[:3] if ch.color else (0.3, 0.3, 0.3)
    pcb_items.append((ch.obj.val(), col, 1.0))

grey, orange, dark = (0.86, 0.86, 0.83), (0.95, 0.55, 0.15), (0.18, 0.18, 0.2)
iso = ((46, -36, -6), (-120, -210, 150), 1.25)

# 1 exploded
items = [(base, grey, 1.0, -30)] + [(s, c, o, 0) for s, c, o in pcb_items] + [(oled, (0.1, 0.2, 0.6), 1, 32), (lid, orange, 1.0, 40)] \
        + [(c, dark, 1, 52) for c in caps] + [(knob, dark, 1, 64)]
scene(items, 'render_exploded.png', ((46, -36, 0), (-140, -260, 190), 1.15), size=(1300, 1500))
# 2 assembled, lid see-through
items = [(base, grey, 1.0, 0)] + [(s, c, o, 0) for s, c, o in pcb_items] + [(oled, (0.1, 0.2, 0.6), 1, 0), (lid, orange, 0.35, 0)] \
        + [(c, dark, 1, 0) for c in caps] + [(knob, dark, 1, 0)]
scene(items, 'render_assembled_xray.png', iso)
# 3 closed
items = [(base, grey, 1.0, 0), (lid, orange, 1.0, 0), (oled, (0.05, 0.05, 0.08), 1, 0)] + [(c, dark, 1, 0) for c in caps] + [(knob, dark, 1, 0)] + [(s, c, o, 0) for s, c, o in pcb_items]
scene(items, 'render_closed.png', iso)
# 4 section through the battery and encoder (cut at board y = 45)
clip = cq.Workplane("XY").box(300, 300, 300).translate((0, -45 + 150, 0)).val()
items = [(base, grey, 1.0, 0), (lid, orange, 1.0, 0)] + [(s, c, o, 0) for s, c, o in pcb_items] + [(c, dark, 1, 0) for c in caps] + [(knob, dark, 1, 0), (oled, (0.1, 0.2, 0.6), 1, 0)]
scene(items, 'render_section.png', ((46, -45, -6), (46, -260, 20), 1.6), clip=clip)
# 5 base with PCB, from the side openings
items = [(base, grey, 1.0, 0)] + [(s, c, o, 0) for s, c, o in pcb_items]
scene(items, 'render_base_pcb.png', ((46, -36, -6), (190, -230, 110), 1.3))
print('ok')
