# Liquid-glass bunch of grapes, ray marched and saved as a still with transparency.
import numpy as np,sys,time
from PIL import Image
W=int(sys.argv[1]); T=time.time(); YAW=float(sys.argv[3]) if len(sys.argv)>3 else 0.
SHAPE=sys.argv[4] if len(sys.argv)>4 else 'grapes'
F=np.float32
ROLL=-.05 if SHAPE=='jiu' else -.16
def rot(a): c,s=np.cos(a),np.sin(a); return c,s
rng=np.random.default_rng(4)
B=[]
for n,R,y,ph,rad in [(5,.50,.60,.2,.30),(5,.47,.24,.85,.30),(4,.36,-.12,.3,.29),(3,.24,-.47,1.1,.27),(1,0,-.80,0,.25)]:
    for k in range(n):
        a=2*np.pi*k/n+ph; j=rng.normal(0,.035,3); B.append((R*np.cos(a)+j[0],y+j[1],R*np.sin(a)+j[2],rad+rng.normal(0,.018)))
drop=(.98,.62,.1,.085),(-.86,-.62,.2,.055)
def smin(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
def ln(x,y,z): return np.sqrt(x*x+y*y+z*z)
def sdf(p):
    x,y,z=p
    d=None
    for b in B:
        e=ln(x-b[0],y-b[1],z-b[2])-b[3]; d=e if d is None else smin(d,e,F(.11))
    sy=y-1.0; sx=x-.20*np.sin(sy*2.6); sy=sy-np.clip(sy,-.2,.46); d=smin(d,ln(sx,sy,z)-.055,F(.15))
    # cross twig, like the top of a cut bunch
    tx=x-.16-np.clip(x-.16,-.30,.34); d=smin(d,ln(tx,y-1.47-.12*(x-.1),z)-.045,F(.08))
    # one leaf, cupped and lobed
    c,s=rot(.42); lx=x-.56; ly=y-1.16; lx,ly=c*lx+s*ly,-s*lx+c*ly
    ly=ly-.10*np.sin(lx*6.)-.22*lx*lx+.18*z*z
    leaf=(ln(lx/.50,ly/.115,z/.27)-1)*.08; d=smin(d,leaf,F(.12))
    for b in drop: d=np.minimum(d,ln(x-b[0],y-b[1],z-b[2])-b[3])
    return d
if SHAPE=='jiu':
    pt=lambda x,y:((x-256)/200.,(292-y)/200.)
    L=[([(185,123),(434,123)],.092),([(270,123),(270,209),(272,232),(270,254),(264,274),(254,292),(241,306),(226,317)],.076),([(341,123),(341,209),(338,250),(340,272),(348,287),(361,295),(378,298),(418,298)],.076),
       ([(198,209),(418,209)],.084),([(198,209),(198,470)],.094),([(418,209),(418,470)],.094),([(198,366),(418,366)],.078),([(198,443),(418,443)],.078)]
    D=[((98,108),(132,134),.085,.145),((80,218),(116,246),.08,.14),((146,330),(96,440),.055,.155)]
    def seg(x,y,z,a,b,r0,r1):
        (ax,ay),(bx,by)=pt(*a),pt(*b); dx,dy=bx-ax,by-ay; h=np.clip(((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy),0,1)
        return ln(x-ax-h*dx,y-ay-h*dy,z)-(r0+(r1-r0)*h)
    def sdf(p):
        x,y,z=p; d=None
        for pts,r in L:
            e=None
            for a,b in zip(pts,pts[1:]):
                g=seg(x,y,z,a,b,F(r),F(r)); e=g if e is None else np.minimum(e,g)
            d=e if d is None else smin(d,e,F(.10))
        for a,b,r0,r1 in D: d=np.minimum(d,seg(x,y,z,a,b,F(r0),F(r1)))
        return d+F(.014)*np.sin(x*5.3+1)*np.sin(y*4.7+.6)
def tilt(p,inv=False):
    x,y,z=p; c,s=rot(.16)
    y,z=c*y-s*z,s*y+c*z
    c,s=rot(ROLL); x,y=c*x-s*y,s*x+c*y
    c,s=rot(YAW); x,z=c*x+s*z,-s*x+c*z
    return [x,y,z]
def untilt(p):   # back to the camera, so the lights stay put while the glass turns
    x,y,z=p; c,s=rot(-YAW); x,z=c*x+s*z,-s*x+c*z
    c,s=rot(-ROLL); x,y=c*x-s*y,s*x+c*y
    c,s=rot(-.16); y,z=c*y-s*z,s*y+c*z
    return [x,y,z]
def march(o,v,sign,n,tmax):
    t=np.zeros_like(o[0]); m=np.full_like(t,9); live=np.arange(t.size)
    for i in range(n):
        p=[o[k][live]+v[k][live]*t[live] for k in range(3)]
        h=sign*sdf(p); m[live]=np.minimum(m[live],h); t[live]+=np.maximum(h,.0008)*.9
        live=live[(h>.0009)&(t[live]<tmax)]
        if live.size==0:break
    return t,m
def normal(p):
    e=F(.0022);n=[0,0,0]
    for s in [(1,-1,-1),(-1,-1,1),(-1,1,-1),(1,1,1)]:
        h=sdf([p[k]+s[k]*e for k in range(3)])
        for k in range(3): n[k]=n[k]+s[k]*h
    l=ln(*n)+1e-9; return [a/l for a in n]
dot=lambda a,b:a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def refl(v,n): d=dot(v,n); return [v[k]-2*d*n[k] for k in range(3)]
def refr(v,n,eta):
    d=dot(v,n); k=1-eta*eta*(1-d*d); q=np.sqrt(np.maximum(k,0)); r=[eta*v[i]-(eta*d+q)*n[i] for i in range(3)]
    tir=k<0; rr=refl(v,n); return [np.where(tir,rr[i],r[i]) for i in range(3)]
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def studio(d,sh=0.):   # strip lights in a dark room, sh shifts them for the colour split
    x,y,z=d
    w=y*3.6+1.1*np.sin(x*2.4+.6)+z*1.5+sh
    a=sm(-.30,.45,np.sin(w))
    b=sm(.86,.97,np.sin(x*3.1-y*1.4+1.+sh*.8))*.8
    top=sm(.55,.9,y)*.9
    return np.clip(a*.92+b+top,0,1.25)
S=2; N=W*S; H=int(W*1.18)*S
yy,xx=np.mgrid[0:H,0:N].astype(F)
span=F(2.75); ux=(xx.ravel()+.5-N/2)/N*span; uy=-(yy.ravel()+.5-H/2)/N*span+(0. if SHAPE=='jiu' else .30)
o=tilt([ux,uy,np.full_like(ux,3)]); z0=np.zeros_like(ux); v=tilt([z0,z0,z0-1])
o=[a.astype(F) for a in o]; v=[a.astype(F) for a in v]
t,m=march(o,v,1,90,6.); hit=m<.0012
rgb=np.zeros((ux.size,3),F); A=np.zeros(ux.size,F)
I=np.where(hit)[0]; oo=[a[I] for a in o]; vv=[a[I] for a in v]
p=[oo[k]+vv[k]*t[I] for k in range(3)]; n=normal(p)
co=np.clip(-dot(n,vv),0,1); fr=.05+.95*(1-co)**4
R=refl(vv,n)
R=untilt(R); rc=studio(R)
out=[]
g=refr(vv,n,F(1/1.33)); q=[p[k]-n[k]*F(.012) for k in range(3)]
t2,_=march(q,g,-1,46,3.); p2=[q[k]+g[k]*t2 for k in range(3)]; n2=normal(p2); n2=[-a for a in n2]
for c,(ior,sh) in enumerate([(1.295,-.13),(1.33,0.),(1.37,.13)]):
    e=refr(g,n2,F(ior)); l=ln(*e)+1e-9; out.append(studio(untilt([a/l for a in e]),sh))
tc=np.stack(out,1)*np.array([1.,.985,.955],F)
col=tc*(1-fr[:,None])*.97+rc[:,None]*fr[:,None]*1.05
L=np.array([-.45,.72,.53],F); L/=np.linalg.norm(L)
sp=np.clip(R[0]*L[0]+R[1]*L[1]+R[2]*L[2],0,1)**60
col=np.clip(col+sp[:,None]*1.1,0,1)
edge=sm(.42,.05,co)            # thin dark rim, as on real glass
col*=1-.45*edge[:,None]*(1-rc[:,None])
br=col.max(1); a=np.clip(.42+.75*br+.35*edge,0,1)
rgb[I]=col*.98+np.array([.02,.03,.01],F); A[I]=a
P=np.concatenate([rgb*A[:,None],A[:,None]],1).reshape(H,N,4).reshape(H//S,S,W,S,4).mean((1,3))
al=P[...,3:]; im=np.concatenate([P[...,:3]/np.maximum(al,1e-4),al],2)
im=Image.fromarray((np.clip(im,0,1)*255+.5).astype('uint8'),'RGBA'); print(im.size,im.getbbox(),round(time.time()-T,1),'s')
im.save(sys.argv[2])
