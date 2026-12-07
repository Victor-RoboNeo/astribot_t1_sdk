"""Render a model-derived schematic. No robot connection, no assumed TCP calibration."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
URDF=ROOT/'astribot_simulation/astribot_descriptions/astribot_t1/model/urdf/astribot_whole_body.urdf'
MESH=Path('/tmp/t1-gripper-mesh')
r=ET.parse(URDF).getroot()
joints={j.find('child').get('link'):j for j in r.findall('joint')}
links={l.get('name'):l for l in r.findall('link')}
B='astribot_gripper_left_base'; E='astribot_arm_left_end_effector'; W='astribot_arm_left_link_7'
def origin(j):
 o=j.find('origin'); xyz=np.array([float(v) for v in o.get('xyz','0 0 0').split()]); a,b,c=map(float,o.get('rpy','0 0 0').split())
 Rx=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
 Ry=np.array([[np.cos(b),0,np.sin(b)],[0,1,0],[-np.sin(b),0,np.cos(b)]])
 Rz=np.array([[np.cos(c),-np.sin(c),0],[np.sin(c),np.cos(c),0],[0,0,1]])
 T=np.eye(4);T[:3,:3]=Rz@Ry@Rx;T[:3,3]=xyz;return T
WB=origin(joints[B]);WE=origin(joints[E]);BE=np.linalg.inv(WB)@WE
assert np.allclose(BE[:3,3],[0,0,.105],atol=1e-6)
Ts={B:np.eye(4)}
def Tbase(name):
 if name not in Ts:
  j=joints[name];Ts[name]=Tbase(j.find('parent').get('link'))@origin(j)
 return Ts[name]
meshes={}
for name,l in links.items():
 if not name.startswith('astribot_gripper_left_'):continue
 v=l.find('visual')
 if v is None:continue
 m=v.find('geometry/mesh')
 if m is None:continue
 f=MESH/Path(m.get('filename')).name
 data=f.read_bytes();n=int.from_bytes(data[80:84],'little')
 arr=np.frombuffer(data, dtype=np.dtype([('normal','<f4',(3,)),('vertices','<f4',(3,3)),('attr','<u2')]), count=n,offset=84)['vertices'].astype(float)
 scale=np.array([float(x) for x in m.get('scale','1 1 1').split()]);arr*=scale
 O=origin(v) if v.find('origin') is not None else np.eye(4)
 T=Tbase(name)@O
 meshes[name]=arr@T[:3,:3].T+T[:3,3]
print('base -> EEF translation [m]', BE[:3,3].tolist())
for name,tri in meshes.items():
 if name.endswith(('L11','R11')):print(name,'bounds [m]',tri.reshape(-1,3).min(0),tri.reshape(-1,3).max(0))

S=2; width,height=1720,1390
im=Image.new('RGB',(width*S,height*S),'#f7f9fc');d=ImageDraw.Draw(im)
fontpath='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
if not Path(fontpath).exists():
 import subprocess
 fontpath=subprocess.check_output(['fc-match','-f','%{file}','Noto Sans CJK SC']).decode()
def font(n):return ImageFont.truetype(fontpath,n*S)
def text(x,y,t,size=24,fill='#1d2939'):
 d.text((int(x*S),int(y*S)),t,font=font(size),fill=fill)
def line(points,fill='#667085',w=2):d.line([(int(x*S),int(y*S)) for x,y in points],fill=fill,width=w*S)
def dot(x,y,fill,r=6):d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=fill)
def arrow(a,b,fill='#667085',w=3):
 line([a,b],fill,w);a=np.array(a,float);b=np.array(b,float);v=(b-a)/np.linalg.norm(b-a);n=np.array([-v[1],v[0]])
 pts=[b,b-12*v+5*n,b-12*v-5*n];d.polygon([tuple(p*S) for p in pts],fill=fill)
def dash(a,b,fill='#98a2b3'):
 a=np.array(a,float);b=np.array(b,float);dist=np.linalg.norm(b-a)
 for t in np.arange(0,dist,12):line([a+(b-a)*t/dist,a+(b-a)*min(t+6,dist)/dist],fill)
def ring(x,y,col,r=8):d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),outline=col,width=3*S)
blue='#1764c0';red='#cc3b42';green='#218559';purple='#7149b8'
text(58,30,'T1：EEF 原点、夹爪与坐标正方向',38)
text(60,88,'依据 simulation 锁定版本的 URDF + STL · 左夹爪零关节角示意 · 不是实时 state',23,'#5c6879')
# Left: actual mesh projection, X_B horizontal and Z_B upward. +Y_B is into page.
text(60,145,'① 夹爪正投影：真实模型轮廓',28)
cx,cy,scale=445,900,3100
P=lambda p:(cx+float(p[0])*scale,cy-float(p[2])*scale)
# All triangles projected at q=0; opposing link meshes are authentic, not approximations.
for name,tris in meshes.items():
 color='#a7b3c4' if name==B else '#66798e' if name.endswith(('L11','R11')) else '#8c9eb3'
 for tri in tris:
  d.polygon([(int(P(v)[0]*S),int(P(v)[1]*S)) for v in tri],fill=color)
# Center line and points
bw=np.linalg.inv(WB)[:3,3];be=BE[:3,3]
wp=P(bw);bp=P([0,0,0]);ep=P(be)
dash((cx,310),(cx,1058))
ring(*wp,'#667085');ring(*bp,purple);dot(*ep,blue,8)
# Labels routed away from fingers
line([wp,(665,wp[1])]);text(675,wp[1]-17,'W：手腕 link_7 原点',23)
line([bp,(665,bp[1])],purple);text(675,bp[1]-17,'B：夹爪 base 原点',23)
line([ep,(125,ep[1])],blue);text(65,ep[1]-68,'E：EEF / tool 原点',24,blue)
# Exact model dimensions on left side
for x,a,b,label in [(105,wp,ep,'150 mm'),(205,bp,ep,'105 mm')]:
 line([(x,a[1]),(x,b[1])],'#63758b')
 for yy in [a[1],b[1]]:line([(x-7,yy),(x+7,yy)],'#63758b',2)
 text(x-48,(a[1]+b[1])/2-14,label,21)
# Distal boundaries: no invented fingertip frame.
tips=[]
for suffix in ['L11','R11']:
 v=meshes['astribot_gripper_left_Link_'+suffix].reshape(-1,3)
 z=v[:,2].max();pts=v[np.abs(v[:,2]-z)<.0002];tip=pts.mean(0);tips.append(tip)
 xy=P(tip);ring(*xy,green,6)
 if suffix=='L11':
  line([xy,(710,xy[1]-45)],green);text(640,xy[1]-93,'指尖远端轮廓',23,green)
mid=np.mean(tips,0);mp=P(mid)
line([P(tips[0]),P(tips[1])],green,2);ring(*mp,green,6)
line([mp,(135,mp[1]-60)],green);text(65,mp[1]-110,'两指远端中点（此零位）',21,green)
text(62,1130,'轮廓按 URDF 全部夹爪关节 q = 0 rad 绘制。',22)
text(62,1170,'该零位不代表 SDK 开合值为 0，也不是当前实机姿态。',22)
text(62,1220,'EEF 位于对称轴上；指尖中点并非 URDF 定义的独立 frame。',22)
# Right panel
text(1010,145,'② EEF 局部正方向',28)
ox,oy=1200,355
arrow((ox,oy),(ox+180,oy),red,4);text(1390,oy-18,'+X_E',26,red)
arrow((ox,oy),(ox,oy+140),green,4);text(ox-40,oy+155,'+Y_E',26,green)
ring(ox,oy,blue,13);line([(ox-7,oy-7),(ox+7,oy+7)],blue,2);line([(ox-7,oy+7),(ox+7,oy-7)],blue,2)
text(1010,245,'与左图同一观察方向',23,'#5c6879')
text(1010,550,'⊗ +Z_E：进入纸面',25,blue)
text(1010,593,'+X_E：夹爪横向；+Y_E：朝手腕',23)
text(1010,633,'EEF 朝向与 link_7 相同，随手腕旋转。',23)
line([(970,704),(1650,704)],'#d9e0e9')
text(1010,730,'③ pose 的位置参考轴（chassis）',27)
ox,oy=1265,965
arrow((ox,oy),(ox+145,oy+62),red,4);text(1418,oy+49,'+X 向前',24,red)
arrow((ox,oy),(ox-145,oy+62),green,4);text(1025,oy+75,'+Y 向机器人左',24,green)
arrow((ox,oy),(ox,oy-135),blue,4);text(ox+12,oy-151,'+Z 向上',24,blue)
dot(ox,oy,'#344054',5)
text(1010,1100,'右手系：X × Y = Z',24)
text(1010,1143,'局部轴的朝向由四元数决定；',23)
text(1010,1181,'不能把 +Y_E 当作机器人左侧。',23)
text(60,1318,'固定变换来自 T1 模型；实机 TCP 是否相同仍需核验。指尖接触点取决于开合、接触位置与实际安装。',22,'#5c6879')
im.resize((width,height),Image.Resampling.LANCZOS).save(OUT/'t1-eef-reference.png')
(OUT/'t1-eef-geometry.json').write_text(json.dumps({'source_commit':'ca8b9f4e3737869570d5c3cf97ca3ccba0168a6e','wrist_to_eef_m':WE.tolist(),'wrist_to_gripper_base_m':WB.tolist(),'gripper_base_to_eef_m':BE.tolist(),'zero_joint_distal_geometry_samples_m':[p.tolist() for p in tips],'distal_sample_definition':'mean of mesh vertices within 0.2 mm of maximum base Z; geometric illustration only, not a named tip or contact frame'},indent=2))
print(OUT/'t1-eef-reference.png')
