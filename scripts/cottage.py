import random, math
random.seed(7)
S=4
V={}
def put(x,y,z,m): V[(x,y,z)]=m
M={
 'grass':[('#55683a','#45552f','#334023')],
 'grass2':[('#5e7240','#4c5c34','#384527')],
 'grass3':[('#4d5f35','#3e4d2b','#2e3a20')],
 'dirt':[('#5a3a22','#4a2e1a','#36200f')],
 'stone':[('#8f8a80','#77726a','#58544e')],'stone2':[('#a29c90','#857f75','#625d56')],'plaster':[('#cbbb98','#b3a382','#877a5f')],'plaster2':[('#c3b391','#ab9b7b','#807358')],'post':[('#86643f','#6e5234','#4f3b25')],'brick':[('#8a5442','#714436','#523127')],'brick2':[('#7e4b3b','#673d31','#4a2c23')],'beam':[('#5a3420','#4a2a19','#331c10')],'roof2':[('#634d3e','#4f3d31','#382b22')],'lamp':[('#fff0a0','#ffd04a','#e0a020')],
 'wall2':[('#6e3826','#5e2e20','#462116')],
 'roof':[('#6b5444','#574336','#3e2f25')],
 'roofe':[('#7f6552','#665040','#4a392d')],
 'win':[('#ffd26a','#f5b942','#e09a2a')],
 'door':[('#4a2416','#4a2416','#3a1c10')],
 'deck':[('#b0743a','#8c5a2c','#6e4520')],
 'chim':[('#6a2e28','#5a2622','#421a17')],
 'bush':[('#647a44','#506237','#3a4828')],
}
TIERS={'t6':('#ffa040','#FF8000','#b35a00'),'t5':('#cf8cf8','#B55CF2','#7e3fb0'),'t4':('#7ab0f5','#3D8EF0','#2a63a8'),'t3':('#86ff70','#1EFF00','#13a800')}
for k,v in TIERS.items(): M[k]=[v]
cx,cy=6,5
# island
for x in range(-12,26):
  for y in range(-12,24):
    d=math.hypot((x-cx)*0.85,(y-cy))
    if d<10+random.uniform(-1.2,0.8):
      put(x,y,0,random.choice(['grass']*5+['grass2','grass3']))
      if d>7: put(x,y,-1,'dirt')
# bushes at rim
for x in range(-12,26):
  for y in range(-12,24):
    d=math.hypot((x-cx)*0.85,(y-cy))
    if 7.5<d<9.5 and (x,y,0) in V and random.random()<0.22: put(x,y,1,random.choice(['bush','grass2']))
# house: storybook cottage, chunky forms, flared slate roof
X0,X1,Y0,Y1,ZT=0,11,0,8,7
for x in range(X0,X1):
  for y in range(Y0,Y1):
    for z in range(1,ZT+1):
      if x in (X0,X1-1) or y in (Y0,Y1-1):
        if z==1: m='stone' if (x+y)%2 else 'stone2'
        elif x in (X0,X1-1) and y in (Y0,Y1-1): m='post'
        elif z==4: m='beam'
        elif y==Y1-1 and x in (5,): m='post'
        else: m='plaster' if z%2 else 'plaster2'
        put(x,y,z,m)
# flared roof profile: (inset from wall, z)
prof=[(-2,ZT),(-1,ZT+1),(0,ZT+2),(0,ZT+3),(1,ZT+4),(1,ZT+5),(2,ZT+6),(2,ZT+7),(3,ZT+8),(3,ZT+9)]
for d,z in prof:
  ya,yb=Y0+d,Y1-1-d
  if ya>yb: continue
  for x in range(X0-1,X1+1):
    for y in {ya,yb}:
      put(x,y,z,'roofe' if x in (X0-1,X1) or d<0 else ('roof' if (x+z)%3 else 'roof2'))
  for y in range(max(ya+1,Y0),min(yb,Y1-1)+1):
    for x in (X0,X1-1):
      if d>=0: put(x,y,z,'post' if z==ZT+2 else ('plaster' if z%2 else 'plaster2'))
for x in range(X0-1,X1+1): put(x,3,ZT+10,'roofe'); put(x,4,ZT+10,'roofe')
# door and windows
for z in range(2,6): put(2,Y1-1,z,'door'); put(3,Y1-1,z,'door')
put(1,Y1,4,'lamp')
for x in (7,8):
  for z in (2,3): put(x,Y1-1,z,'win')
for y in (3,4):
  for z in (2,3,5,6): put(X1-1,y,z,'win')
for y in (3,4):
  for z in (ZT+4,ZT+5): put(X1-1,y,z,'win')
# dormer on front slope
for x in range(5,9):
  for y in (Y1-2,Y1-1):
    for z in range(ZT+1,ZT+4): put(x,y,z,'post' if x in (5,8) else ('win' if y==Y1-1 and z in (ZT+1,ZT+2) else 'plaster'))
for x in range(4,10): put(x,Y1-1,ZT+4,'roofe'); put(x,Y1-2,ZT+5,'roof')
# chunky brick chimney on the right gable
for z in range(1,ZT+13):
  for x in (X1,X1+1):
    for y in (5,6): put(x,y,z,'brick' if (z+x+y)%2 else 'brick2')
for x in (X1-1,X1+2):
  for y in (4,7): pass
for x in (X1,X1+1):
  for y in (5,6): put(x,y,ZT+13,'stone2')
# porch
for x in range(1,5):
  for y in range(Y1,Y1+2): put(x,y,1,'stone2' if (x+y)%2 else 'stone')
# building blocks 2x2x2 in tier colours, right of house
def block(x,y,z,t):
  for i in range(2):
    for j in range(2):
      for k in range(2): put(x+i,y+j,z+k,t)
block(12,0,1,'t4'); block(12,2,1,'t6'); block(14,1,1,'t3'); block(12,1,3,'t5')
block(6,10,1,'t3'); block(-4,5,1,'t6')
# render
def P(x,y,z): return ((x-y)*S, (x+y)*S/2 - z*S)
W,H=260,230; OX,OY=W//2-8,95
buf=[[None]*W for _ in range(H)]
def fill(poly,col):
  xs=[p[0]+OX for p in poly]; ys=[p[1]+OY for p in poly]
  for py in range(int(min(ys)),int(max(ys))+1):
    for px in range(int(min(xs)),int(max(xs))+1):
      cxp,cyp=px+0.5,py+0.5; inside=False; n=len(xs)
      for i in range(n):
        x1,y1,x2,y2=xs[i],ys[i],xs[(i+1)%n],ys[(i+1)%n]
        if (y1>cyp)!=(y2>cyp) and cxp < (x2-x1)*(cyp-y1)/(y2-y1)+x1: inside=not inside
      if inside and 0<=px<W and 0<=py<H: buf[py][px]=col
for (x,y,z) in sorted(V,key=lambda v:(v[0]+v[1]+v[2],v[2])):
  t,l,r=M[V[(x,y,z)]][0]
  if (x,y,z+1) not in V: fill([P(x,y,z+1),P(x+1,y,z+1),P(x+1,y+1,z+1),P(x,y+1,z+1)],t)
  if (x+1,y,z) not in V: fill([P(x+1,y,z),P(x+1,y+1,z),P(x+1,y+1,z+1),P(x+1,y,z+1)],r)
  if (x,y+1,z) not in V: fill([P(x,y+1,z),P(x+1,y+1,z),P(x+1,y+1,z+1),P(x,y+1,z+1)],l)
# outline
OUT='#0d0805'
o=[row[:] for row in buf]
for y in range(H):
  for x in range(W):
    if buf[y][x] is None and any(0<=x+dx<W and 0<=y+dy<H and buf[y+dy][x+dx] for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))): o[y][x]=OUT
buf=o
# flowers
for _ in range(14):
  for _ in range(200):
    x,y=random.randrange(W),random.randrange(H)
    if buf[y][x] in ('#55683a','#5e7240','#4d5f35'): buf[y][x]='#d8ccb0'; break
ys=[y for y in range(H) for x in range(W) if buf[y][x]];xs=[x for y in range(H) for x in range(W) if buf[y][x]]
bx0,by0,bx1,by1=min(xs)-4,min(ys)-30,max(xs)+5,max(ys)+5
rects=[]
for y in range(H):
  x=0
  while x<W:
    c=buf[y][x]
    if c is None: x+=1; continue
    s=x
    while x<W and buf[y][x]==c: x+=1
    rects.append(f'<rect x="{s}" y="{y}" width="{x-s}" height="1.03" fill="{c}"/>')
import zlib,struct
w,h=bx1-bx0,by1-by0
def hexc(c): return bytes(int(c[i:i+2],16) for i in (1,3,5))+b'\xff'
raw=b''
for y in range(by0,by1):
  raw+=b'\x00'+b''.join(hexc(buf[y][x]) if 0<=y<H and 0<=x<W and buf[y][x] else b'\x00\x00\x00\x00' for x in range(bx0,bx1))
def ch(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
png=b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+ch(b'IDAT',zlib.compress(raw,9))+ch(b'IEND',b'')
from pathlib import Path
(Path(__file__).resolve().parent.parent/'web/src/features/landing/cottage.png').write_bytes(png)
print('png',w,h,len(png))
