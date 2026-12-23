"""relieve gris con sombras, para elegir cámara: no hay pintura"""
import sys,time,numpy as np
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'motor'))
import render3d as R3, terreno as TR, escena as ES
from PIL import Image, ImageDraw
niv,cum,_=ES.terreno()
E=cum['Everest']
V=dict(
 gokyo=dict(latlon=(27.9617,86.6830),ojo=30,rumbo=83,hfov=34,cy=.52,sol=(262,14)),
 kala=dict(latlon=(27.9958,86.8285),ojo=60,rumbo=95,hfov=58,cy=.70,sol=(265,12)),
 kangshung=dict(latlon=(28.005,87.06),z_abs=6400,rumbo=262,hfov=52,cy=.60,sol=(80,14)),
 aireno=dict(latlon=(28.055,86.845),z_abs=7600,rumbo=133,hfov=48,cy=.52,sol=(300,16)),
 n1=dict(latlon=(28.195,86.827),ojo=60,rumbo=165,hfov=15,cy=.62,sol=(285,16)),
 n2=dict(latlon=(28.142,86.852),ojo=40,rumbo=164.5,hfov=16,cy=1.02,sol=(285,16)),
 n3=dict(latlon=(28.06,86.845),z_abs=6600,rumbo=138,hfov=38,cy=.60,sol=(300,16)),
 g1=dict(latlon=(27.9617,86.6830),ojo=30,rumbo=82.5,hfov=15,cy=.72,sol=(262,14)),
 k1=dict(latlon=(27.9958,86.8285),ojo=60,rumbo=93,hfov=30,cy=1.05,sol=(265,12)),
 g2=dict(latlon=(27.975,86.75),z_abs=5900,rumbo=80,hfov=26,cy=.66,sol=(262,14)),
 norte=dict(latlon=(28.142,86.852),ojo=40,rumbo=162,hfov=26,cy=.80,sol=(285,16)),
 norte2=dict(latlon=(28.085,86.875),z_abs=5900,rumbo=158,hfov=38,cy=.72,sol=(285,16)),
 collado=dict(latlon=(27.9735,86.9300),ojo=6,rumbo=345,hfov=62,cy=.88,sol=(100,18)),
 collado2=dict(latlon=(27.966,86.930),z_abs=8000,rumbo=352,hfov=50,cy=.62,sol=(100,18)),
 sombra=dict(en_cumbre='Everest',ojo=14,rumbo=275,hfov=74,cy=.30,sol=(92,2.0)),
 ne1=dict(latlon=(28.0035,86.9440),ojo=25,rumbo=222,hfov=50,cy=.55,sol=(110,24)),
 ne2=dict(latlon=(28.0015,86.9405),ojo=30,rumbo=224,hfov=52,cy=.60,sol=(110,24)),
 ne3=dict(latlon=(27.9985,86.9370),z_abs=8480,rumbo=226,hfov=50,cy=.60,sol=(110,24)),
 arista=dict(latlon=(28.0045,86.947),z_abs=8300,rumbo=228,hfov=50,cy=.55,sol=(100,18)),
)
W,H=800,450; sale=[]
for k in (sys.argv[2:] or V):
    e=V[k]; t=time.time()
    cam=ES.camara_de(e,W,H)
    b=R3.render(cam,niv,sol=R3.vector_sol(*e['sol']),tmax=130000.0)
    if k==(sys.argv[2:] or list(V))[0]: print({q:getattr(v,'shape',None) for q,v in b.items()})
    n=np.stack([b['nx'],b['ny'],b['nz']],-1) if 'nx' in b else b['n']; d=b['dist']; l=R3.vector_sol(*e['sol'])
    s=b['vis']; g=np.clip((n*np.array(l)).sum(-1),0,1)
    im=40+170*g*(s if s is not None else 1)+30*np.clip(n[...,2],0,1); f=np.exp(-np.where(np.isfinite(d),d,0)/90000); im=im*f+150*(1-f); im[~np.isfinite(d)]=215
    I=Image.fromarray(np.clip(im,0,255).astype(np.uint8)); ImageDraw.Draw(I).text((8,6),f'{k}  z={cam.z:.0f}',fill=0); sale.append(np.array(I)); print(k,round(time.time()-t,1),'s')
while len(sale)%2: sale.append(np.zeros_like(sale[0]))
Image.fromarray(np.vstack([np.hstack(sale[i:i+2]) for i in range(0,len(sale),2)])).save(sys.argv[1])
