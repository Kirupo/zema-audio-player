import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq
from vtkhelp import scene
import zema_slim_cad as z
base, lid = z.wall_cuts(z.make_base()).val(), z.wall_cuts(z.make_lid()).val()
caps = [z.make_cap(x, y).val() for x, y in z.KEYS.values()]
acr = z.make_acrylic().val()
pcb = [(ch.obj.val(), ch.color.toTuple()[:3] if ch.color else (0.3, 0.3, 0.3), 1.0) for ch in z.make_pcb().children]
grey, orange, dark, glass = (0.86, 0.86, 0.83), (0.95, 0.55, 0.15), (0.15, 0.15, 0.17), (0.75, 0.88, 1.0)
iso = ((0, 0, 0), (-90, -160, 120), 1.3)
scene([(base, grey, 1, -22)] + [(s, c, o, 0) for s, c, o in pcb] + [(acr, glass, 0.6, 18), (lid, orange, 1, 26)] + [(c, dark, 1, 36) for c in caps],
      'render_exploded.png', ((0, 0, 0), (-110, -190, 160), 1.1), size=(1300, 1500))
scene([(base, grey, 1, 0)] + [(s, c, o, 0) for s, c, o in pcb] + [(acr, glass, 0.6, 0), (lid, orange, 0.3, 0)] + [(c, dark, 1, 0) for c in caps],
      'render_xray.png', iso)
scene([(base, grey, 1, 0), (lid, orange, 1, 0), (acr, glass, 0.6, 0)] + [(c, dark, 1, 0) for c in caps] + [(s, c, o, 0) for s, c, o in pcb],
      'render_closed.png', iso)
scene([(base, grey, 1, 0), (lid, orange, 1, 0)] + [(c, dark, 1, 0) for c in caps] + [(s, c, o, 0) for s, c, o in pcb],
      'render_side_ports.png', ((0, 0, 0), (170, -120, 60), 1.4))
clip = cq.Workplane("XY").box(300, 300, 300).translate((0, 10.05 + 150, 0)).val()
scene([(base, grey, 1, 0), (lid, orange, 1, 0), (acr, glass, 0.8, 0)] + [(s, c, o, 0) for s, c, o in pcb] + [(c, dark, 1, 0) for c in caps],
      'render_section.png', ((0, 10, 0), (0, -200, 10), 1.5), clip=clip)
print('ok')
