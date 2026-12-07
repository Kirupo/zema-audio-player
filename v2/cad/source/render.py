import os; os.environ['PYOPENGL_PLATFORM']='osmesa'
import trimesh, pyrender, numpy as np, glob, sys
from PIL import Image
def look_at(eye,target,up):
    f=(target-eye).astype(float);f/=np.linalg.norm(f);r=np.cross(f,up);r/=np.linalg.norm(r);u=np.cross(r,f)
    m=np.eye(4);m[:3,0]=r;m[:3,1]=u;m[:3,2]=-f;m[:3,3]=eye;return m
COL={'Base':(0.16,0.17,0.19,1),'Lid':(0.86,0.52,0.18,1),'Window':(0.55,0.7,0.85,0.35),'Cap':(0.1,0.1,0.1,1),
     'ref_PCB':(0.1,0.42,0.22,1),'ref_LCD':(0.03,0.03,0.05,1),'ref_LiPo':(0.75,0.75,0.8,1),'ref':(0.6,0.6,0.62,1)}
def col(n):
    for k in ['ref_PCB','ref_LCD','ref_LiPo','Base','Lid','Window','Cap','ref']:
        if k in n: return COL[k]
def render(name, files, eye, explode=None, size=(1600,1200)):
    sc=pyrender.Scene(bg_color=[0.93,0.94,0.96,1],ambient_light=[0.35,0.35,0.35])
    for f in files:
        n=os.path.basename(f)[:-4]; m=trimesh.load(f)
        if explode: m.apply_translation([0,0,explode(n)])
        mat=pyrender.MetallicRoughnessMaterial(baseColorFactor=col(n),metallicFactor=0.1,roughnessFactor=0.6,alphaMode='BLEND' if col(n)[3]<1 else 'OPAQUE')
        sc.add(pyrender.Mesh.from_trimesh(m,material=mat,smooth=False))
    c=np.array([0.0,-3.0,0.0 if not explode else 10.0]); pose=look_at(np.array(eye),c,np.array([0,0,1.0]))
    sc.add(pyrender.PerspectiveCamera(yfov=np.deg2rad(30)),pose=pose)
    sc.add(pyrender.DirectionalLight(intensity=3.0),pose=pose)
    sc.add(pyrender.DirectionalLight(intensity=2.0),pose=look_at(np.array([120,80,160.0]),c,np.array([0,0,1.0])))
    r=pyrender.OffscreenRenderer(*size); im,_=r.render(sc); Image.fromarray(im).save(name)
S='out/stl/'
closed=[S+'ZemaV3_Base.stl',S+'ZemaV3_Lid.stl',S+'ZemaV3_Window_acrylic.stl']+glob.glob(S+'Cap_*.stl')+[S+'ref_LCD_panel.stl']
render('render_closed.png',closed,[95,-170,150])
def ex(n):
    if 'Base' in n: return -40
    if 'LiPo' in n: return -22
    if 'Lid' in n or 'Window' in n: return 45
    if 'Cap' in n: return 30
    return 0
allf=[f for f in glob.glob(S+'*.stl') if 'KeyCap' not in f]
render('render_exploded.png',allf,[150,-200,140],explode=ex,size=(1400,1600))
