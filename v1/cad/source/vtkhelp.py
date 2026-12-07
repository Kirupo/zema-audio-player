import os, sys, vtk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq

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

