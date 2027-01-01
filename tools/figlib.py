"""Small drawing helper for data/figures/notes/*.svg (labels are 'English|Hindi'). Not used by build.py; import it in a throw-away script:
    import sys; sys.path.insert(0,'tools'); from figlib import *
    f=F(420,300,'Title|शीर्षक'); f.text(10,20,'Label|लेबल','b'); f.save('name')
Classes are listed in tools/site.css under .nf."""
import math, json, html, pathlib
OUT=pathlib.Path(__file__).resolve().parent.parent/'data/figures/notes'
def L(t):  # 'English|Hindi' or plain
    t=html.escape(t,quote=False)
    return '[['+t+']]' if '|' in t else t
n1=lambda v:('%.1f'%v).rstrip('0').rstrip('.')
class F:
    def __init__(s,w,h,title,wide=False): s.w,s.h,s.o,s.title,s.wide,s.mk=w,h,[],title,wide,set()
    def raw(s,x): s.o.append(x); return s
    def rect(s,x,y,w,h,c,r=0): return s.raw(f'<rect x="{n1(x)}" y="{n1(y)}" width="{n1(w)}" height="{n1(h)}"'+(f' rx="{r}"' if r else '')+f' class="{c}"/>')
    def circ(s,x,y,r,c): return s.raw(f'<circle cx="{n1(x)}" cy="{n1(y)}" r="{n1(r)}" class="{c}"/>')
    def ell(s,x,y,a,b,c,rot=0): return s.raw(f'<ellipse cx="{n1(x)}" cy="{n1(y)}" rx="{n1(a)}" ry="{n1(b)}" class="{c}"'+(f' transform="rotate({rot} {n1(x)} {n1(y)})"' if rot else '')+'/>')
    def line(s,x1,y1,x2,y2,c='l'): return s.raw(f'<path d="M{n1(x1)} {n1(y1)}L{n1(x2)} {n1(y2)}" class="{c}"/>')
    def path(s,d,c='l'): return s.raw(f'<path d="{d}" class="{c}"/>')
    def poly(s,pts,c,close=True): return s.path('M'+'L'.join(f'{n1(x)} {n1(y)}' for x,y in pts)+('Z' if close else ''),c)
    def smooth(s,pts,c,close=False):  # Catmull-Rom through points
        P=pts; d=f'M{n1(P[0][0])} {n1(P[0][1])}'
        N=len(P)
        for i in range(N-1 if not close else N):
            p0=P[i-1] if i or close else P[0]; p1=P[i]; p2=P[(i+1)%N]; p3=P[(i+2)%N] if (i+2<N or close) else P[-1]
            d+=f'C{n1(p1[0]+(p2[0]-p0[0])/6)} {n1(p1[1]+(p2[1]-p0[1])/6)} {n1(p2[0]-(p3[0]-p1[0])/6)} {n1(p2[1]-(p3[1]-p1[1])/6)} {n1(p2[0])} {n1(p2[1])}'
        return s.path(d+('Z' if close else ''),c)
    def head(s,x,y,a,c,z=8):  # arrow head at x,y pointing at angle a (radians)
        q=[(x,y),(x-z*math.cos(a-.45),y-z*math.sin(a-.45)),(x-z*math.cos(a+.45),y-z*math.sin(a+.45))]
        col=' '.join(t for t in c.split() if t[0]=='c' and t[1:].isdigit())
        return s.poly(q,(col+' f') if col else 'ink')
    def arrow(s,x1,y1,x2,y2,c='l',z=8,both=False):
        a=math.atan2(y2-y1,x2-x1); s.line(x1+(z*.7*math.cos(a) if both else 0),y1+(z*.7*math.sin(a) if both else 0),x2-z*.7*math.cos(a),y2-z*.7*math.sin(a),c); s.head(x2,y2,a,c,z)
        return s.head(x1,y1,a+math.pi,c,z) if both else s
    def curve(s,pts,c='l',z=8):  # smooth line with a head at the end
        (xa,ya),(xb,yb)=pts[-2],pts[-1]
        if len(pts)>2: xa,ya=xa*.45+xb*.55+(pts[-2][0]-pts[-3][0])*.12,ya*.45+yb*.55+(pts[-2][1]-pts[-3][1])*.12
        a=math.atan2(yb-ya,xb-xa); e=(xb-z*.7*math.cos(a),yb-z*.7*math.sin(a))
        s.smooth(list(pts[:-1])+[e],c); return s.head(xb,yb,a,c,z)
    def text(s,x,y,t,c=''): return s.raw(f'<text x="{n1(x)}" y="{n1(y)}"'+(f' class="{c}"' if c else '')+f'>{L(t)}</text>')
    def lines(s,x,y,ts,c='',dy=17):
        for i,t in enumerate(ts): s.text(x,y+i*dy,t,c)
        return s
    def num(s,x,y,n,c='c1',r=10): s.circ(x,y,r,c+' f'); return s.text(x,y+4.5,str(n),'num')
    def save(s,name):
        (OUT/f'{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {s.h}" role="img"'+(' data-wide="1"' if s.wide else '')+f'><title>{L(s.title)}</title>'+''.join(s.o)+'</svg>\n',encoding='utf-8')
        return s
G=json.load(open(pathlib.Path(__file__).resolve().parent.parent/'data/atlas/geo.json'))
def dp(p,e):
    if len(p)<3: return p
    (ax,ay),(bx,by)=p[0],p[-1]; dx,dy=bx-ax,by-ay; n=math.hypot(dx,dy) or 1e-9; m,k=0,0
    for i in range(1,len(p)-1):
        d=abs((p[i][0]-ax)*dy-(p[i][1]-ay)*dx)/n if n>1e-8 else math.hypot(p[i][0]-ax,p[i][1]-ay)
        if d>m: m,k=d,i
    return dp(p[:k+1],e)[:-1]+dp(p[k:],e) if m>e else [p[0],p[-1]]
def simp(r,P,e):
    pts=[P(r[i],r[i+1]) for i in range(0,len(r),2)]
    if pts[0]==pts[-1] and len(pts)>4:
        k=len(pts)//2; return dp(pts[:k+1],e)[:-1]+dp(pts[k:],e)
    return dp(pts,e)
def gpath(rings,P,e,close=True,small=0):
    d=''
    for r in rings:
        q=simp(r,P,e)
        if len(q)<2: continue
        xs=[a for a,_ in q]; ys=[b for _,b in q]
        if (max(xs)-min(xs))+(max(ys)-min(ys))<small: continue
        d+='M'+'L'.join(f'{n1(a)} {n1(b)}' for a,b in q)+('Z' if close else '')
    return d
KX=math.cos(math.radians(23))
def PI(lo,la): return ((lo-67.2)*KX*14.9,(37.8-la)*14.9)   # India, 420 wide
def PW(lo,la): return ((lo+180)*2,(84-la)*2)                 # world, 720 x 312
def clip(pts,x0,y0,x1,y1):
    def side(P,ins,cut):
        o=[]
        for i in range(len(P)):
            a,b=P[i-1],P[i]
            if ins(b):
                if not ins(a): o.append(cut(a,b))
                o.append(b)
            elif ins(a): o.append(cut(a,b))
        return o
    def cx(v): return lambda a,b:(v,a[1]+(b[1]-a[1])*(v-a[0])/(b[0]-a[0]))
    def cy(v): return lambda a,b:(a[0]+(b[0]-a[0])*(v-a[1])/(b[1]-a[1]),v)
    for ins,cut in((lambda p:p[0]>=x0,cx(x0)),(lambda p:p[0]<=x1,cx(x1)),(lambda p:p[1]>=y0,cy(y0)),(lambda p:p[1]<=y1,cy(y1))):
        if pts: pts=side(pts,ins,cut)
    return pts
def area(rings,P,e,small,box):
    d=''
    for r in rings:
        pts=clip([P(r[i],r[i+1]) for i in range(0,len(r),2)],*box)
        if len(pts)<4: continue
        k=len(pts)//2; q=dp(pts[:k+1],e)[:-1]+dp(pts[k:]+[pts[0]],e)[:-1]
        xs=[a for a,_ in q]; ys=[b for _,b in q]
        if len(q)<3 or (max(xs)-min(xs))+(max(ys)-min(ys))<small: continue
        d+='M'+'L'.join(f'{a:.0f} {b:.0f}' if e>=.9 else f'{n1(a)} {n1(b)}' for a,b in q)+'Z'
    return d
