"""Eight native 320 x 180 pixel stage paintings, back to front.

All layers share the registration of the logical stage.  Composite with
Image.alpha_composite in mapping order.  Time is in turns, not seconds.
"""
from math import sin, cos, tau, sqrt
from random import Random
import numpy as np
from PIL import Image, ImageDraw

WORLDS = ('forest', 'desert', 'city', 'space', 'cave', 'coast', 'room', 'snow')
W, H = 320, 180


def _colors(s):
    return ['#' + c for c in s.split()]


class _Stage:
    def __init__(self, seed, phase):
        self.r = Random(seed)
        self.t = tau * (phase % 1)
        self.layers = {}

    def layer(self, name):
        self.im = self.layers[name] = Image.new('RGBA', (W, H))
        self.d = ImageDraw.Draw(self.im)
        return self.d

    def wash(self, stops):
        """Palette steps with sparse ordered transition pixels."""
        p = np.array([list(bytes.fromhex(c)) for c in stops.split()])
        y, x = np.indices((H, W))
        f = y / (H-1) * (len(p)-1)
        i = np.minimum(f.astype(int), len(p)-2)
        a = np.clip(np.floor((f-i)*8 + .41*((x+y)%2))/8, 0, 1)[..., None]
        self.im.paste(Image.fromarray((p[i]*(1-a)+p[i+1]*a).astype('uint8')))

    def glint(self, x, y, c, n=2):
        self.d.line((x-n+1, y, x+n-1, y), c)
        self.d.line((x, y-n, x, y+n), c)

    def stars(self, count, h):
        for j in range(count):
            x, y = self.r.randrange(W), self.r.randrange(h)
            c = _colors('556391 8999be fde9cf')[int(1.49+1.48*sin(j*6.8+self.t))]
            if j % 19:
                self.d.point((x, y), c)
            else:
                self.glint(x, y, c, 1+int(sin(self.t+j) > 0))

    def clouds(self, positions, ramp):
        d, r = self.d, self.r
        shade, mid, rim = _colors(ramp)
        for x, y, w in positions:
            x += round(3*sin(self.t+y))
            peaks = [(r.uniform(-.6,.5), r.uniform(.06,.26)) for _ in range(6)]
            for i in range(-w, w):
                h = max(b-abs(i/w-a)**1.6*1.9 for a,b in peaks)
                h = int(max(0,h*w+sin(i*.4)+sin(i*.9)))
                if h:
                    d.line((x+i,y-h,x+i,y),shade)
                    d.line((x+i,y-h,x+i,y-h*.6),mid)
                    if h>2:d.point((x+i,y-h),rim)
            for _ in range(10):
                u = r.randint(x-w,x+w//2); v = y+r.randint(-2,4)
                d.line((u,v,u+r.randint(4,w//2),v),r.choice([shade,mid]))

    def ridge(self, points, color, rough=1):
        ys = np.interp(np.arange(W), np.arange(len(points))*319/(len(points)-1), points)
        for step in [23, 8, 3, 1]:
            xp = np.arange(0,W+step,step)
            ys += np.interp(np.arange(W),xp,[self.r.uniform(-1,1) for _ in xp])*sqrt(step)*rough
        for x,y in enumerate(ys):self.d.line((x,int(y),x,H),color)
        return ys.astype(int)

    def pine(self, x, y, h, c, frost=None):
        d, r = self.d, self.r
        d.line((x,y,x,y-h),c,1+h//36)
        for j in range(2,h*9//10,2):
            v = y-h+j
            for direction in [-1,1]:
                a = x+direction*int(j*r.uniform(.12,.29))
                b = v+int(j*.13)
                d.polygon([(x,v-2),(a,b),(x,b)],c)
                if frost and r.random()<.63:d.line((x,v-2,a,b-1),frost)

    def ripple(self, top, palette, count, center=None):
        d, r = self.d, self.r
        p = _colors(palette)
        for j in range(count):
            y = r.randrange(top, H)
            x = r.randint(-15,W)+round(4*sin(self.t+j))
            c = r.choice(p[:-1]); length = r.randrange(2,7+(y-top)//4)
            if center is not None and j%6==0:
                x = center+r.randint(-8,8)+int((y-top)*.6*sin(self.t+j))
                c = p[-1]
            d.line((x,y,x+length,y),c)

    def leaves(self, x, y, w, h, palette):
        d, r = self.d, self.r
        p = _colors(palette)
        for _ in range(w*2):
            u = r.uniform(-1,1); v = r.uniform(-1,1)*sqrt(1-u*u)
            a, b = x+round(u*w), y+round(v*h)
            k = r.randrange(3,9); z = r.randrange(2,6)
            i = int(v<.1)
            d.polygon([(a-k,b),(a-k//2,b-z),(a+2,b-z-1),(a+k,b+1),(a,b+z)],p[i])
            for j in range(5):
                f, g = a+r.randrange(-k,k), b+r.randint(-z-2,0)
                d.line((f,g,f+2,g-1),p[i+r.randint(0,2)])

    def forest(self):
        r = self.r
        self.layer('morning'); self.wash('77bfa8 fff4bd d1df82 618759')
        d = self.layer('grove')
        for k,c in enumerate(_colors('c6d492 97c18a 5c9f78')):
            for j in range(16):
                x = r.randrange(W); y = r.randint(102,120); w = r.randint(2,6)
                a = x+r.randint(-16,16)
                d.polygon([(x-w,y),(x+w,y),(a+2,0),(a-2,0)],c)
                d.line((x,78,a+24,39,a+22,22),c,2)
            self.ridge([81+k*10,100+k*10,115+k*9,95+k*10,82+k*9],c)
        for x in range(0,W,24):
            self.leaves(x,r.randint(-4,15),29,17,'468266 60a065 88bc60 b0d864')
        d = self.layer('lightshafts')
        for x,w in [(133,13),(169,34),(214,5),(224,17)]:
            d.polygon([(x,0),(x+w,0),(x+w-65,129),(x-88,129)],(255,254,184,58))
        d = self.layer('roots')
        for x,s,y in [(69,1,113),(253,-1,114),(18,1,143),(306,-1,139)]:
            pts=[(-26,0),(-9,-16),(-11,-42),(-28,-91),(-37,-151),(8,-151),(5,-90),(17,-63),(39,-87),(45,-120),(52,-125),(47,-84),(13,-41),(15,-17),(29,-5),(52,2),(17,2),(0,11)]
            d.polygon([(x+i*s,y+j) for i,j in pts],'#193f43')
            for i in range(10):
                u = r.randint(-8,11); v = r.randrange(-23,3)
                d.line([(x+s*(u-10),0),(x+s*(u-6),y-85),(x+s*u,y-42),(x+s*u,y-20),(x+s*(u+v),y)],r.choice(_colors('26534a 336550 163540')),r.randint(1,3))
            for j in range(4):
                u = x+s*r.randint(11,48); v = r.randint(13,71)
                d.line((u,0,u,v),'#305b46')
                for k in range(0,v,6):d.line((u,k,u+(-1)**(k//6)*3,k+3),'#609751',2)
            self.leaves(x,6,66,27,'163b40 20604c 368153 6da947')
            self.leaves(x,y,41,11,'173b40 25634f 44854c 99c451')
        d = self.layer('trail')
        self.ridge([119,125,130,124,112],'#367858')
        d.polygon([(170,118),(148,127),(182,134),(122,141),(83,180),(241,180),(197,151),(216,135),(159,126),(179,118)],'#d4ad6b')
        for _ in range(1300):
            x,y = r.randrange(W),r.randint(122,179)
            if self.im.getpixel((x,y))[:3]==(212,173,107):
                d.line((x,y,x+r.randrange(1,10),y),r.choice(_colors('f3cf7c c4935c')))
            elif not 95<x<231 or y<139:
                d.line((x,y,x+r.randrange(-2,3),y-r.randint(1,5)),r.choice(_colors('1b5448 7ba84b 97bd4f')))
        for _ in range(330):
            y=r.randint(132,179); x=int(169+sin(y*.18)*11+r.choice([-1,1])*(y-116)*1.1)+r.randint(-8,8)
            d.line((x,y,x+2,y-r.randrange(2,6)),r.choice(_colors('27614a 599348 91b64b')))
        d = self.layer('ferns')
        for x in [0,27,57,279,306]:
            self.leaves(x,178,34,17,'102837 123b3c 27604a 448d4e')
            for _ in range(6):
                a,b=x+r.randint(-22,22),r.randint(136,174)
                d.line((a,b,a,b+6),'#fbcb8b');d.pieslice((a-4,b-4,a+4,b+3),180,360,'#fa7252');d.point((a,b-3),'#fff4b9')
        self.layer('pollen')
        for j in range(56):
            self.glint(r.randint(0,W)+round(4*sin(self.t+j)),r.randint(23,143)+round(4*cos(self.t+j)),'#fff9ac',1+(j%9==0))

    def desert(self):
        self.layer('heat');self.wash('863e61 ed7862 ffc875 ffe299 da7048')
        self.d.ellipse((179,29,237,87),'#fff1b3')
        self.clouds([(59,44,64),(284,26,52),(196,68,52)],'ef895e ffad68 ffc576')
        d = self.layer('mesas')
        for x,y,w in [(0,70,40),(48,61,18),(78,70,7),(112,84,28),(249,80,14),(294,62,22)]:
            for i in range(-w-24,w+25):
                z=y+int(6*max(abs(i)-w,0)**.7)+self.r.randint(-1,1)
                d.line((x+i,z,x+i,130),'#be6251' if i<w*.46 else '#ee9456')
                if i%7==0:d.line((x+i,z,x+i,z+self.r.randint(1,17)),'#cf7249')
        d = self.layer('dunes')
        for k,c in enumerate(_colors('fbb054 e67a42 bd5037 873448')):
            b=96+20*k
            for x in range(W):
                y=int(b+9*sin(x*.026+k*2.9)+4*cos(x*.04+k))
                d.line((x,y,x,H),c);d.point((x,y),'#ffcd70')
                length=int(18*max(0,cos(x*.026+k*2.9)))
                d.line((x,y+1,x,y+1+length),_colors('f69649 cf5039 9c3840 642e45')[k])
        d = self.layer('caravan_gate')
        for x,h in [(42,55),(100,45)]:
            y=134-h
            d.polygon([(x-14,136),(x-10,y),(x+8,y),(x+14,136)],'#662e43')
            d.polygon([(x+4,y),(x+9,y),(x+15,136),(x+8,136)],'#e97340')
            for j in [0,4,8,30]:d.line((x-11,y+j,x+10,y+j),'#e78b4f',2)
            for j in [-8,0,8]:d.rectangle((x+j-2,y-5,x+j+2,y),'#813946')
            for u in [-6,0]:d.rectangle((x+u,y+13,x+u+2,y+21),'#311f39')
        d.rectangle((50,98,92,133),'#8e3e40');d.line((49,97,92,97),'#ffc262',2)
        for i in range(4):
            d.arc((51+i,102+i,91-i,144-i),180,360,'#feb251' if i%2 else '#592641')
        d.pieslice((55,106,87,142),180,360,0);d.rectangle((55,124,87,135),0)
        for x,y in [(42,75),(100,84)]:
            d.line((x,y,x,y-23),'#632735');d.polygon([(x,y-23),(x+15,y-20),(x+24,y-23+round(3*sin(self.t))),(x+17,y-15),(x,y-13)],'#277274')
        d = self.layer('sand')
        for j in range(170):
            x=self.r.randrange(320)+round(9*sin(self.t+j));y=self.r.randrange(107,180)
            d.line((x,y,x+self.r.randint(1,6),y),'#ffcc70' if y<146 else '#b95842')
        for x,y,s in [(278,162,6),(300,164,3),(15,175,4)]:
            for w,c in [(s+2,'#482338'),(s,'#214347'),(1,'#52805a')]:
                d.line((x,y,x,y-6*s),c,w);d.line((x-2*s,y-5*s,x-2*s,y-3*s,x+2*s,y-3*s,x+2*s,y-4*s),c,w)
            d.line((x-1,y-6*s,x+1,y-6*s-2),'#ff9480',3)

    def city(self):
        r = self.r
        self.layer('sky');self.wash('161734 423370 c05787 f7a08e 734f86');self.stars(64,78)
        self.d.ellipse((118,32,148,62),'#fce2cf');self.d.ellipse((125,29,150,56),'#593972')
        self.clouds([(210,44,66),(59,72,43)],'894477 b05183 e68298')
        for k,c in enumerate(_colors('6c417a 392c5f 181c3b')):
            d = self.layer(('distance','towers','district')[k]); x=-8
            while x<W:
                w=r.randrange(8+7*k,22+11*k); y=r.randrange(57+16*k,110+11*k)
                if k==2 and (x<50 or x>234):y-=70
                d.rectangle((x,y,x+w,160),c);d.rectangle((x+3,y-4,x+w-5,y+1),c)
                d.line((x+6,y-3,x+6,y-r.randint(4,21)),c)
                d.line((x,y,x+w,y),'#ee7b9a');d.line((x+1,y,x+1,150),'#82508b')
                for j in range(y+5,153,5):
                    for i in range(x+4,x+w-2,5):
                        if r.random()<.52:d.line((i,j,i+2,j),r.choice(_colors('6a6998 40bbca f4908d ffd596')))
                x+=w+r.randint(1,4)
        d=self.layer('signage')
        for x,y,c in [(42,51,'#f969b1'),(270,74,'#56eff0'),(23,85,'#5fa5ff')]:
            d.rectangle((x-1,y-1,x+14,y+40),'#131736');d.rectangle((x,y,x+13,y+39),outline=c)
            for j in range(y+5,y+33,10):
                d.line((x+3,j+5,x+7,j,x+10,j+5),c,2);d.line((x+4,j+6,x+10,j+6),c)
        for h in [12,23]:
            d.line([(i,int(h+46*sin(i*.0115))) for i in range(20,275)],'#1e1639')
        d=self.layer('promenade');d.rectangle((0,149,W,H),'#222040')
        for x in range(0,320,17):d.line((x,136,x,150),'#14152d',3)
        for y in [135,143,149]:d.line((0,y,W,y),'#11152f',2)
        for x in range(0,W,23):d.line((x,150,x+(x-160)//5,179),'#3d3460')
        for y in [151,156,165,178]:d.line((0,y,W,y),'#49335c')
        d=self.layer('rain')
        for j in range(195):
            a,b=r.randrange(320),r.randrange(180)
            y=(b+int(180*self.t/tau))%180
            d.line((a,y,a-1,y+4),(140,181,228,92))
            u=r.choice([45,270])+r.randint(-11,11);v=r.randrange(150,180)
            d.line((u,v,u+r.randint(2,13),v),'#b94389' if u<100 else '#3686a0')

    def space(self):
        r=self.r
        self.layer('nebula')
        y,x=np.indices((H,W)); f=0
        for n in (4,8,16,32,64):
            cloud=Image.frombytes('L',(n,n),bytes(r.randrange(256) for i in range(n*n)))
            f=f+(np.asarray(cloud.resize((W,H),Image.Resampling.BICUBIC)).astype(float)-127)/n**.6
        f=f+110-abs(y-114+.29*x+f*.56)*1.8
        colors=np.array([list(bytes.fromhex(i)) for i in '080d23 101431 191a40 292054 442860 743276 a54d85 f299a1'.split()],dtype='uint8')
        self.im.paste(Image.fromarray(colors[np.clip((f//21).astype(int),0,7)]))
        self.layer('starlight');self.stars(510,179)
        d=self.layer('saturn');cx,cy=214,69
        for front in [False,True]:
            for rad in [61,65,66,67,68,69,74,78]:
                pts=[]
                for i in range(281):
                    a=(i/280+int(not front))*tau/2
                    u=rad*cos(a);v=rad*.24*sin(a)
                    pts.append((cx+round(u),cy+round(v-u*.32)))
                d.line(pts,'#fbc49f' if front else '#996491')
            if not front:
                for j in range(-46,47):
                    for i in range(-46,47):
                        dist=i*i+j*j
                        if dist>46**2:continue
                        z=sqrt(46**2-dist); l=(-i*.9-j*.48+z*.32)/46
                        band=int(j+i*.22+z*.21+sin(i*.19+j*.14))%17
                        k=(band<4)+(band<2)
                        idx=min(7,max(0,int(5*l)+2+k)) if l>-.19 else 0
                        if dist>45**2 and l>0:idx=7
                        d.point((cx+i,cy+j),_colors('21183f 372259 633366 925176 c76e76 f99577 ffc18b ffe2ae')[idx])
        d=self.layer('moon');d.ellipse((72,65,94,87),'#8cb5d8');d.ellipse((76,67,95,88),'#292550')
        d=self.layer('basalt')
        self.ridge([131,150,115,142,146,134,121],'#413566',1.5)
        ys=self.ridge([119,144,150,151,151,147,117],'#14162f',.55)
        for i,j in enumerate(ys):
            d.line((i,j,i,j+int(5+4*sin(i*.18))),'#77649b');d.point((i,j),'#c9abd3')
        for _ in range(70):
            a,b=r.randrange(W),r.randrange(156,180);w=r.randrange(2,14)
            d.ellipse((a-w,b-1,a+w,b+1),'#2c2852');d.line((a-w,b,a+w,b),'#0d1126')

    def cave(self):
        r=self.r
        self.layer('depths');self.wash('13142a 17405d 3aa598 93e6bc 1c6479')
        for i,c in enumerate(_colors('26667a 21425d 17203d')):
            d=self.layer(('vault','spires','arch')[i])
            for x in range(W):
                y=int((.003+i*.0006)*(x-164)**2+24-i*13+6*sin(x*.08)+4*cos(x*.31))
                d.line((x,0,x,y),c)
                if x%6==0:
                    d.polygon([(x-5,y-9),(x,y+r.randint(6,40)),(x+5,y-8)],c)
            self.ridge([68+i*15,107+i*14,132+i*12,109+i*14,65+i*15],c,1.5)
        d=self.layer('falls')
        for x in range(119,267):
            y=64+int(3*cos(.14*x)+2*sin(x*.52)+max(0,180-x)*1.4+max(0,x-221)*.5)
            if y>=141: continue
            d.line((x,y,x,141),'#215567' if x%16<9 else '#225869');d.line((x,y,x,y+3),'#40858b')
            if x%4==0:d.line((x,y+4,x,y+r.randrange(5,23)),'#23405a')
        for x in range(180,201):
            y=63+int(3*cos(.14*x)+2*sin(x*.52));d.line((x,y,x,147),r.choice(_colors('61c8c0 c4f4cc 7be3d7')))
            b=y+int((r.random()+self.t/tau)%1*65);d.line((x,b,x,b+8),'#e5ffe0')
        d=self.layer('pool');d.rectangle((0,141,W,H),'#18435e')
        self.ripple(141,'225b76 317f89 52a5a9 b9ffe2',205,190)
        for i in range(18):
            x=r.randint(175,207);y=r.randint(137,144);d.ellipse((x-3,y-2,x+3,y+2),'#9cecd0')
        d=self.layer('crystals')
        for x,y in [(26,135),(282,134),(59,155),(307,166),(6,177)]:
            for j in range(6):
                u=x+r.randint(-24,24);v=y-r.randint(12,66);a=x+r.randint(-6,6)
                p=_colors('173e67 1c8096 3cdad0 afffe2' if j%3 else '452467 74379d c373e4 f7b4ef')
                d.polygon([(a-5,y),(u-6,v+12),(u,v),(u+6,v+11),(a+7,y)],p[0]);d.polygon([(a,y),(u,v+11),(u+5,v+11),(a+6,y)],p[1]);d.polygon([(u-6,v+12),(u,v),(u+6,v+11),(u,v+15)],p[2]);d.line((u,v,u-6,v+12,a-5,y),p[3])
            self.leaves(x,y,33,9,'0f1931 182342 1f3750 24526b')
        d=self.layer('fireflies')
        for j in range(38):self.glint(r.randrange(320),r.randrange(42,140)+int(3*sin(j+self.t)),'#aeffcd',1+(j%5==0))

    def coast(self):
        self.layer('sky');self.wash('448bc2 7ed4df fce6bf 77cdd2 4288a4')
        self.clouds([(44,41,72),(88,55,63),(215,65,50),(284,30,56),(168,76,30)],'abd6dd fff2dd fffae9')
        d=self.layer('headland');self.ridge([77,86,96,92,102,92,72],'#619daa')
        d=self.layer('sea');d.rectangle((0,97,W,H),'#328aa6');d.line((0,97,W,97),'#c9f2e2')
        self.ripple(98,'266f95 50afbe 87d5cb fff0c5',400,206)
        d=self.layer('beacon')
        ys=self.ridge([83,76,83,142,205,222,215],'#35516a')
        d.rectangle((0,116,320,180),0)
        for x in range(150):
            y=ys[x]
            if y>=115:continue
            d.line((x,y,x,min(115,y+int(12+9*sin(.29*x)))),'#816963');d.line((x,y,x,min(115,y+5)),'#708441');d.point((x,y),'#e2ca60')
            if x%5==0:d.line((x,115,x+6,115),'#e6f6df')
        for j,c in enumerate(_colors('fff4d5 d64944 fff4d5 d64944')):
            y=78-12*j;w=12-j
            d.polygon([(61-w,y),(62-w,y-12),(60+w,y-12),(61+w,y)],c)
            d.line((60+w,y-12,61+w,y),'#a57870',4);d.rectangle((60,y-9,62,y-5),'#32425b')
        d.rectangle((51,19,71,30),'#263b56');d.rectangle((54,20,68,27),'#ffcb56');d.line((61,19,61,28),'#fff7b4',3)
        d.polygon([(47,19),(61,10),(75,19)],'#b33539');d.line((61,5,61,10),'#263b56');d.line((48,29,74,29),'#213956',3)
        for x,y in [(145,36),(158,42),(199,30),(213,27),(139,47)]:
            a=int(2*sin(self.t+x));d.line((x-5,y+a,x-2,y,x,y+2,x+2,y,x+5,y+a),'#304361')
        d=self.layer('breakers')
        for x in range(W):
            y=int(163-.00043*x*x+sin(x*.14)*2+3*sin(self.t+x*.04))
            d.line((x,y,x,H),'#efb975');d.line((x,y,x,y+7),'#c28662');d.line((x,y-7,x,y+3),'#7adbc8');d.line((x,y-3,x,y+self.r.randrange(4)),'#fff8d9')
        for _ in range(120):
            x=self.r.randrange(W);y=self.r.randrange(115,H)
            if y>173-.00043*x*x:d.line((x,y,x+3,y),'#ffe396')

    def room(self):
        r=self.r
        d=self.layer('plaster');self.wash('30233b 985149 e89657 562e38')
        for x in range(0,W,19):d.line((x,0,x,145),'#673444')
        for j in range(500):
            x,y=r.randrange(W),r.randrange(142);d.line((x,y,x,y+r.randint(1,9)),'#894448')
        d=self.layer('window');d.rounded_rectangle((105,7,217,139),52,'#3a1e35');d.rounded_rectangle((112,14,210,124),48,'#7274ad')
        d.ellipse((158,29,188,59),'#fff1c4')
        for x in range(115,207,4):
            self.pine(x,100,r.randint(14,48),'#273e5a','#8090b7')
        for x in [112,144,176,208]:d.line((x,45 if x in (112,208) else 19,x,110),'#45263b',4)
        for y in [54,82,102]:d.line((112,y,210,y),'#45263b',4)
        d.rectangle((103,103,217,141),'#86403d');d.rectangle((100,101,220,106),'#43243a');d.line((100,101,220,101),'#f5a361')
        d=self.layer('shelves')
        for x in [0,234]:
            d.rectangle((x,8,x+85,150),'#2d1c34')
            for y in [40,69,98,127]:
                for a in range(x+5,x+81,6):
                    h=r.randint(10,23);c=r.choice(_colors('993e46 7b5654 315969 4f7771 b7643e'))
                    d.rectangle((a,y-h,a+4,y),c);d.line((a,y-h,a,y),'#d48a52');d.line((a+1,y-4,a+4,y-4),'#fdc372')
                d.rectangle((x,y,x+85,y+5),'#6d3a3b');d.line((x,y,x+85,y),'#c47b45')
        d=self.layer('drapes')
        for x,s in [(89,1),(230,-1)]:
            for j,c in enumerate(_colors('552139 9e3540 ce5440 8c2941')):
                u=x+j*s*8;d.polygon([(u,9),(u+s*15,9),(x+s*5,81),(u,134),(u-s*8,131),(x-s*7,81)],c)
            d.line((x-8,79,x+8,79),'#ffbc53',4)
        d.rectangle((0,0,W,8),'#2c1e33');d.line((0,8,W,8),'#b36a42')
        d=self.layer('floor');d.rectangle((0,140,W,H),'#76403e')
        for x in range(0,W,24):d.line((x,140,x+(x-160)//3,179),'#412438')
        for y in [141,148,158,173]:d.line((0,y,W,y),'#422434');d.line((0,y+1,W,y+1),'#ac6141')
        for j,c in enumerate(_colors('3b2335 d99653 983340 f4b85f 842e42')):d.ellipse((66+j*5,147+j,255-j*5,177-j),c)
        for x in [121,160,199]:d.polygon([(x-16,162),(x,156),(x+16,162),(x,168)],'#dfa150');d.line((x-6,162,x+6,162),'#813448',3)
        d=self.layer('desk')
        for x in [13,72]:d.rectangle((x,120,x+9,162),'#351c33')
        d.rectangle((3,116,91,125),'#422039');d.line((3,116,91,116),'#f4a750',2)
        for i in range(3):d.rectangle((43+i*3,110-i*6,76+i*3,114-i*6),'#edc583',outline='#873b37')
        d.rectangle((22,99,28,115),'#fcda8d')
        d=self.layer('candlelight')
        for rad in [29,17,9]:d.ellipse((25-rad,94-rad,25+rad,94+rad),(255,180,65,1000//rad))
        d.polygon([(22,97),(25+round(2*sin(self.t)),86),(28,96),(25,99)],'#ffe977');d.line((25,93,25,97),'#fff9d3')
        for j in range(28):d.point((r.randint(7,91),r.randint(49,109)+round(4*cos(j+self.t))),'#ffe597')

    def snow(self):
        self.layer('arctic');self.wash('101830 214073 658bbc f7b8be e9ddda');self.stars(130,89)
        d=self.layer('aurora')
        for j in range(3):
            for x in range(W):
                y=int(31+9*j+12*sin(x*.034+j+self.t)+4*sin(.09*x+j)+.035*x)
                h=int(33+8*cos(x*.1)+self.r.randint(-4,4))
                for k in range(h):
                    d.point((x,y-k),(92,242,199,int((1-k/h)**2*(77+48*sin(x*.043+j)))))
        d=self.layer('range')
        for k,c in enumerate(_colors('7086b3 445d94')):
            ys=self.ridge(([86,46,91,66,104,54,81,58,96],[90,76,103,91,108,93,72,96,98])[k],c,.65)
            for x,y in enumerate(ys):
                h=int(max(0,14+sin(x*.26)*4+sin(x*.1)*5+(ys[x-4]-y)*1.2))
                d.line((x,y,x,y+h),'#f5e0e1' if ys[x-4]>y else '#a1bdec')
        d=self.layer('firs')
        for x in range(0,320,3):self.pine(x,131,self.r.randrange(12,40),'#2b4474','#89abd9')
        d=self.layer('drifts');self.ridge([115,124,130,119,110],'#91add7',.3);self.ridge([134,130,139,132,131],'#c0d6f1',.2)
        for i in range(120):
            x,y=self.r.randrange(320),self.r.randrange(142,180);d.line((x,y,x+self.r.randrange(3,19),y),'#a2bce5')
        d=self.layer('lodge');d.rectangle((215,109,266,139),'#59364a')
        for y in range(110,139,4):d.line((216,y,265,y),'#864952')
        d.rectangle((248,85,255,106),'#502f4a');d.polygon([(206,114),(238,88),(273,115)],'#341f3d');d.line((206,111,238,86,273,112),'#e9ebf5',5)
        for x in [221,246]:
            d.rectangle((x,117,x+12,130),'#ffb545',outline='#382848');d.line((x+6,117,x+6,130),'#7e4044');d.line((x,123,x+12,123),'#89464a')
        d=self.layer('pines')
        for x,h in [(29,119),(61,80),(5,76),(303,95),(320,117)]:self.pine(x,154,h,'#13264a','#87addc')
        self.ridge([143,154,171,165,158,140],'#e6e9f6',.4)
        d=self.layer('flakes')
        for j in range(195):
            x=self.r.randrange(320)+int(6*sin(j+self.t));y=int(self.r.randrange(180)+180*self.t/tau)%180
            self.glint(x,y,'#f6fbff',1+(j%17==0))


def world(key, size=(320, 180), seed=0, phase=0.0):
    """Return deterministic ordered RGBA layers. The first is opaque."""
    if key not in WORLDS:
        raise ValueError('Unknown world: ' + str(key))
    w,h = size
    if not isinstance(w,int) or not isinstance(h,int) or w<128 or h<96:
        raise ValueError('Expected integer dimensions of at least 128x96')
    stage = _Stage(seed,phase)
    getattr(stage,key)()
    if (w,h)==(W,H):return stage.layers
    return {k:v.resize((w,h), Image.Resampling.NEAREST) for k,v in stage.layers.items()}


if __name__ == '__main__':
    from pathlib import Path
    sheet=Image.new('RGB',(W*2+12,H*4+20),'#131624')
    for i,key in enumerate(WORLDS):
        art=Image.new('RGBA',(W,H))
        for layer in world(key,seed=43).values():art.alpha_composite(layer)
        sheet.paste(art,(4+(i%2)*(W+4),4+(i//2)*(H+4)))
    sheet.resize((sheet.width*2,sheet.height*2),Image.Resampling.NEAREST).save(Path(__file__).resolve().parents[1]/'examples/world_test.png')
