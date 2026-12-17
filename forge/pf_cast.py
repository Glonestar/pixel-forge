"""Native pixel actors and objects. Coordinates are integer pixels; no resampling.

Run this module to render the inspection sheet. Standard library + Pillow only.
"""
from math import cos, sin, tau
from random import Random
from pathlib import Path
from PIL import Image, ImageDraw

CAST = {
    'ranger': (48,56,8,95), 'robot': (48,48,8,120), 'fox': (56,40,8,120),
    'pine': (64,96,1,1000), 'inn': (112,104,1,1000), 'crystal': (40,48,8,110),
    'portal': (72,88,12,90), 'lantern': (32,48,8,120), 'panel': (128,64,1,1000),
    'coin': (32,32,8,90), 'iso_house': (96,96,1,1000),
}


def ramp(s):
    return tuple('#'+c for c in s.split())


K='#19152c'
G=ramp('68364a a85539 cd7736 f8b542 ffde78 fff5bd')
T=ramp('192b45 17485c 167477 29aa91 79deb2 d4ffcd')
A=ramp('332441 643c49 95584a c88758 ecba78 ffe2a2')
S=ramp('25223e 41395b 5e5676 8b8aa1 bfc4c6 f0efdc')
B=ramp('28205c 49378a 4b64ca 459be9 52e3ff dffffc')
R=ramp('4b203e 8a2a46 ba3943 ec5840 ff8a45 ffc478')


class Pen:
    def __init__(self, size, seed, phase):
        self.img=Image.new('RGBA',size)
        self.d=ImageDraw.Draw(self.img)
        self.r=Random(seed)
        self.t=tau*phase
        self.f=int(phase*8)%8
        self.y=0

    def coords(self, xy):
        return [v+self.y if i%2 else v for i,v in enumerate(xy)]

    def p(self,c,*xy,o=None):
        self.d.polygon(self.coords(xy),c,o)

    def l(self,c,*xy,w=1):
        self.d.line(self.coords(xy),c,w)

    def b(self,c,x,y,u,v,o=None,r=0):
        self.d.rounded_rectangle((x,y+self.y,u,v+self.y),r,c,o)

    def e(self,c,x,y,u,v,o=None):
        self.d.ellipse((x,y+self.y,u,v+self.y),c,o)

    def gem(self,x,y,n,C):
        self.p(C[2],x,y-n,x+n,y,x,y+n,x-n,y,o=K)
        self.p(C[4],x,y-n+1,x+n-1,y,x,y+1,x-n+1,y)
        self.l(C[5],x-1,y,x,y-1)

    def flash(self,x,y,n,c):
        self.l(c,x-n+1,y,x+n-1,y)
        self.l(c,x,y-n,x,y+n)


def ranger(a):
    p,l,b=a.p,a.l,a.b
    f=a.f
    bob=(0,1,0,-1)[f%4]
    # Stance, toe-off and swing. Each foot moves in counterphase to its hand.
    for near in (0,1):
        i=(f+near*4)%8
        x,y=[(33,51),(29,51),(24,51),(19,51),(14,50),(16,47),(22,46),(29,48)][i]
        k=round((x+24)/2)+(1,0,0,1,2,4,5,4)[i]
        for c,w in [(K,8),(S[1+near],6),(A[1],3)]:
            l(c,23,31+bob,k,40+bob,x,y-1,w=w)
        b(A[1],x-3,y-5,x+3,y+1,K,1)
        b(A[2],x-3,y-2,x+6,y+2,K,2)
        l(A[4],x-1,y-2,x+3,y-2)
        l(G[2],x-2,y-5,x+2,y-5)
    a.y=bob
    d=round(2*sin(a.t))
    p(T[1],21,20,11,29,4,36+d,10,36+d,7,40+d,19,38,28,30,o=K)
    p(T[3],20,23,14,32,6,35+d,11,30)
    l(G[3],10,38+d,17,36,20,34)
    x=32+round(5*cos(a.t))
    l(K,26,24,x,32,w=7);l(T[2],26,24,x,32,w=5)
    a.e(A[3],x-2,30,x+3,35,K)
    p(T[2],20,19,29,21,30,31,33,37,26,36,23,39,14,36,18,30,o=K)
    p(T[3],26,22,29,24,29,31,25,34)
    b(A[1],17,29,30,32,K);b(G[3],25,29,28,32,K)
    b(A[2],12,19,20,31,K,2);l(A[4],13,23,18,23)
    x=19-round(6*cos(a.t));y=32-abs(d)
    for c,w in [(K,8),(T[2],6),(T[3],3)]:l(c,19,23,17,27,x,y,w=w)
    a.e(A[2],x-3,y-2,x+3,y+3,K);l(A[4],x-1,y-1,x+1,y-1)
    p(R[2],23,17,10,17+d,3,14+d,6,19+d,3,21+d,17,22,24,21,o=K)
    l(R[4],6,17+d,12,19+d,18,18)
    # Hawk hood, folded brim, feather, scarf.
    p(T[2],12,20,15,12,12,8,21,5,29,5,35,9,37,14,33,15,31,21,22,23,o=K)
    p(T[3],14,8,22,6,29,6,34,9,24,9,19,13,19,10)
    p(K,20,17,25,11,32,10,35,14,33,20,28,23,22,21)
    p(A[3],24,15,30,12,33,14,33,19,30,21,25,20)
    p(A[5],28,14,32,14,32,17,34,18,30,20,27,18)
    b(K,29,14,30,17);l(A[1],26,13,31,13)
    l(T[4],17,19,23,11,31,9,35,12)
    p(R[3],15,14,8,11,5,5,12,7,16,12,o=K);l(G[4],8,8,16,15)
    a.gem(16,15,3,G)
    p(R[2],17,18,26,20,34,19,32,23,26,26,20,23,o=K)
    l(R[4],20,20,26,22,32,21)


def robot(a):
    b,l,e=a.b,a.l,a.e
    a.y=round(1.25*sin(a.t))
    shell=(G,R,T)[a.r.randrange(3)]
    for x in (17,30):
        h=round(2*cos(a.t+x))
        a.p(B[3],x-3,36,x+3,36,x,42+h)
        l(B[5],x,36,x,40+h)
        b(S[2],x-4,31,x+4,36,K,2);l(B[4],x-2,36,x+2,36)
    b(S[1],13,21,34,34,K,4);b(S[4],15,22,32,31,K,3)
    l(S[5],16,27,18,29,22,29);a.gem(25,29,4,B)
    for x,i in [(8,-1),(39,1)]:
        y=26+round(2*sin(a.t)*i)
        l(K,x+2*i,y,x+3*i,y+7,x+i,y+9,w=3)
        l(S[3],x+2*i,y+5,x+i,y+8)
        b(shell[2],x-4,y-5,x+4,y+4,K,3)
        b(shell[4],x-3,y-4,x+1,y+1,None,2);l(S[0],x-2,y+2,x+2,y+2)
    l(K,14,11,10,5,w=2);e(shell[3],8,3,12,7,K)
    b(S[2],6,13,41,22,K,3)
    b(S[3],9,8,38,25,K,6);b(S[5],11,9,36,21,None,5)
    b(shell[3],15,9,20,12);l(shell[5],16,9,19,9)
    b(K,13,12,36,23,None,4);b(T[0],15,13,34,19,None,3)
    l(S[2],16,14,19,14);l(S[4],10,7,13,10)
    for x in (20,30):
        h=0 if a.f==5 else 2
        b(B[4],x-1,17-h,x+1,17+h,None,1);l(B[5],x,17-h,x,17)
    l(B[4],24,20,26,20)
    for x in (8,39):l(shell[4],x,15,x,19)


def fox(a):
    p,l,b=a.p,a.l,a.b
    u=round(3*sin(a.t));v=round(1.5*cos(a.t))
    p(R[2],24,27,12,31,6,27,2,17+u,8,19+u,12,15+u,19,17+u,22,22,o=K)
    p(R[4],21,25,13,27,5,22+u,12,16+u,17,17+u)
    p(A[5],3,18+u,8,20+u,12,16+u,10,22+u,14,23+u,8,26)
    l(G[5],12,18+u,17,19+u);l(A[5],7,21+u,11,23+u,w=2)
    for x in (25,36):
        b(A[1],x,27,x+4,36,K,1);l(K,x+2,35,x+5,35,w=2)
    a.y=v
    a.e(R[3],18,17,41,32,K)
    p(R[4],19,25,23,19,34,18,36,26,29,29,25,26)
    a.y=0
    for x in (21,33):
        p(R[3],x-1,25+v,x+5,26+v,x+3,33,x+6,36,x,36,x-1,31,o=K)
        b(S[0],x,33,x+4,35)
    a.y=v
    p(A[5],32,20,44,22,41,28,38,27,36,31,32,27)
    p(R[3],29,24,31,16,28,5,37,11,42,10,49,5,48,16,50,20,53,21,46,26,37,26,o=K)
    p(A[1],31,14,30,8,36,13);p(A[1],43,12,48,7,47,14)
    p(R[4],32,15,40,11,46,14,46,20,40,23)
    p(A[5],31,19,38,22,44,20,47,21,49,19,52,21,46,25,36,25,32,23,35,23)
    for x in (38,47):
        b(K,x,17,x+1,19 if a.f!=5 else 17);l(G[5],x-1,15,x,15)
    b(K,50,20,52,21);l(A[1],47,23,49,22)
    l(T[1],30,23,36,26,43,26,w=2);a.gem(41,27,2,G)


def pine(a):
    p,l=a.p,a.l
    p(A[1],21,93,28,84,31,21,35,33,36,84,44,93,34,91,27,93,o=K)
    l(A[3],25,91,31,84,32,72,w=2);l(A[2],35,78,34,88,39,91)
    for i in reversed(range(7)):
        y=3+i*9;w=8+i*3;h=16+i
        x=32+a.r.randint(-2,2)
        p(T[0],x,y,x-w,y+h+6,x-5,y+h+3,x+1,y+h+8,x+w,y+h+3,o=K)
        for side in (1,-1):
            for j in (3,2,1):
                span=w*j//3+a.r.randint(-1,1)
                u=x+side*span;v=y+7+j*5+a.r.randint(-2,2)
                c=1+int(side<0)
                p(T[c],x,y,u-side*3,v-7,u,v-3,u-side*4,v-4,u-side*2,v,x+side*2,v-4,x,v-1)
                l(T[c+1],x,y+2,u-side*3,v-6,u,v-3)
                for k in range(4):
                    xx=u-side*(k*2);yy=v-k-3
                    l(T[c+1],xx,yy,xx-side,yy-2)
                if a.r.random()<.68:l(T[c+2],u-side*4,v-8,u-side,v-5)
                for z in range(2,span,4):
                    q=x+side*z;d=y+int((v-y)*z/span)
                    l(T[c+1],q-side,d,q+side,d+3,q+side*3,d+4)
                    if side<0:l(T[4],q,d,q+side,d+2)
        p(T[3],x,y,x-4,y+8,x-1,y+7,x,y+10,x+1,y+4)
        l(T[4],x,y+1,x-2,y+5)


def window(a,x,y):
    b,l=a.b,a.l
    b(A[1],x-7,y-9,x+7,y+7,K,3);b(G[2],x-5,y-7,x+5,y+5,K,2)
    b(G[4],x-4,y-4,x+4,y+4);l(G[5],x-3,y+2,x-1,y)
    l(A[1],x,y-6,x,y+5);l(A[1],x-5,y-2,x+5,y-2)
    b(A[2],x-8,y+5,x+8,y+8,K);l(A[4],x-7,y+6,x+6,y+6)


def inn(a):
    b,p,l=a.b,a.p,a.l
    # Stone chimney, half-timbered plaster, tall forward gable and projecting sign.
    b(S[2],72,9,82,38,K);b(S[3],70,7,84,12,K);l(S[5],71,8,83,8)
    for y in range(14,28,5):l(S[1],73,y,81,y);l(S[4],74,y+1,77,y+1)
    b(A[3],11,46,93,98,K);b(A[5],13,55,91,90);b(A[4],48,55,91,64)
    for x in range(12,92,10):
        b(S[2],x,90,x+9,97,S[1],1);l(S[4],x+1,91,x+7,91)
    for x in (12,45,69,90):b(A[2],x,49,x+3,96,K);l(A[3],x+1,57,x+1,92)
    p(T[0],25,21,81,21,99,55,11,55,o=K)
    for j in range(7):
        y=22+j*4
        for x in range(39+(j%2)*4,80+j*2,8):
            c=a.r.choice([1,2,2,2,3]);b(T[c],x,y,x+8,y+5,T[0],2);l(T[c+1],x+1,y+1,x+6,y+1)
    l(K,80,20,99,52,w=4);l(T[3],80,20,98,51,w=2)
    l(K,43,20,80,20,w=4);l(T[4],42,19,80,19)
    b(A[2],10,52,98,57,K);l(A[4],11,53,97,53)
    p(A[4],8,49,34,10,60,49,60,54,8,54,o=K)
    for x in (15,24,33,42,51):b(A[1],x,16+abs(33-x)*3//2,x+2,54,K)
    for c,w in [(K,9),(R[1],7),(R[3],4),(G[3],1)]:l(c,5,53,34,10,63,53,w=w)
    a.gem(34,8,5,G);window(a,34,39);b(A[2],7,51,61,56,K);l(A[4],8,52,60,52)
    for x in (18,51,75):
        l(A[2],x-2,66,x+5,58,w=2);l(A[3],x+1,62,x+4,59)
    for x in (25,58,81):
        window(a,x,74)
        for j in range(13):
            xx=x+a.r.randint(-7,7);yy=a.r.randint(78,82);l(T[2],xx,yy,xx+1,yy+2)
            if j%2:a.e(R[4],xx-1,yy-2,xx+1,yy)
    b(A[1],32,62,47,97,K,6);b(A[2],34,65,45,96,K,5)
    for x in (36,39,42):l(A[1],x,69,x,94)
    a.gem(39,74,5,G);a.e(G[4],42,83,44,85,K)
    for y in (95,98):b(S[3],31-(y-95),y,48+y-95,y+3,K)
    l(A[1],91,59,105,59,100,59,100,65,w=3);a.e(A[2],92,63,109,80,K);a.e(A[0],94,65,107,78,G[3]);a.gem(101,71,5,G)
    # Banner folds and a tavern barrel.
    b(A[2],4,84,16,98,K,3);l(A[4],7,86,7,95);l(A[1],13,86,13,96)
    for y in (87,94):l(S[1],4,y,16,y,w=2);l(S[4],6,y,10,y)


def iso_house(a):
    p,l,b=a.p,a.l,a.b
    p(T[0],2,67,46,46,93,67,93,71,49,93,2,71,o=K)
    p(T[3],2,67,46,45,93,67,49,89,o=K)
    for i in range(60):
        x=a.r.randint(7,87);y=67+a.r.randint(-1,1)*((43-abs(x-47))//2-1)
        l(a.r.choice(T[2:5]),x,y,x+1,y)
    p(A[4],13,42,30,18,50,54,50,82,13,64,o=K)
    p(A[2],50,54,80,39,80,67,50,82,o=K)
    for u,v in ((14,42),(48,56),(78,41)):
        l(A[0],u,v,u,v+21,w=3);l(A[3],u-1,v,u-1,v+21)
    for y in (50,62):l(A[1],14,y,50,y+18,80,y+3,w=2)
    for x,y in [(58,61),(70,55)]:
        p(G[4],x-4,y-5,x+4,y-9,x+4,y+3,x-4,y+7,o=K);l(A[1],x,y-6,x,y+4);l(A[1],x-4,y,x+4,y-4)
        l(A[0],x-5,y+8,x+5,y+3,w=2)
    p(A[1],24,68,24,50,30,49,37,56,37,75,o=K);l(A[3],26,52,26,68);a.gem(31,57,3,G)
    p(R[1],8,43,28,21,63,4,87,42,51,61,28,27,o=K)
    p(R[3],28,21,63,4,87,42,51,61,o=K)
    for j in range(1,7):
        x=28+3*j;y=21+5*j
        l(R[1],x,y,x+35,y-17);l(R[4],x+1,y+1,x+34,y-15)
        for i in range(4+j%2,33,8):l(R[2],x+i,y-i//2,x+i+2,y-i//2+4)
    l(A[0],8,43,28,21,51,60,87,42,w=4);l(G[3],7,42,28,19,52,59,87,41)
    for i in (0,1):
        u=24-i*4;v=68+2*i
        p(S[2],u,v,u+14,v+7,u+10,v+10,u-4,v+3,o=S[0]);l(S[4],u,v,u+13,v+6)
    l(G[4],28,19,63,2,w=2);a.gem(30,39,6,T)
    b(S[1],62,8,70,24,K);b(S[3],60,7,72,12,K);l(S[5],61,8,71,8)


def crystal(a):
    p,l=a.p,a.l
    a.y=round(2*sin(a.t))
    p(B[1],8,17,21,5,32,15,29,30,18,41,9,30,o=K)
    p(B[3],9,17,21,6,16,20,10,29);p(B[4],16,20,21,6,27,18)
    p(B[2],17,21,27,18,18,39);p(B[3],27,18,30,16,28,29,18,39)
    p(B[5],10,17,20,8,15,18);l(B[4],10,25,13,31,18,38)
    l(B[5],21,6,31,15);l(B[4],16,20,30,16)
    for i in range(3):
        t=a.t+i*tau/3;x=round(19+15*cos(t));y=round(22+13*sin(t))
        a.flash(x,y,2+i%2,B[5])


def portal(a):
    e,l,b,p=a.e,a.l,a.b,a.p
    for i,c in enumerate((K,S[1],S[3],S[2],S[0],B[3],B[4],B[0])):
        e(c,5+i,7+i,66-i,81-i)
    for i in range(18):
        t=i*tau/18
        x,y=round(36+27*cos(t)),round(44+33*sin(t))
        l(K,x,y,round(36+31*cos(t)),round(44+37*sin(t)))
        if i%3==1:a.gem(x,y,4,B)
    for i in range(4):
        for j in range(74):
            t=i*tau/4+j*.08+a.t;u=22-j*.28
            x=round(35+u*cos(t));y=round(44+u*1.27*sin(t))
            e(B[1+int(j<50)+int(j<20)],x-1,y-2,x+1,y+2)
            if j%9==0:a.flash(x,y,1,B[4])
    for j in range(9):
        x=a.r.randrange(21,51);y=round(24+(a.r.randrange(36)-a.t*40/tau)%40)
        a.flash(x,y,1+j%2,B[5])
    for x in (11,60):
        p(S[2],x-7,78,x-2,59,x,53,x+5,65,x+7,78,o=K)
        l(S[4],x-5,75,x,58,x+1,70);a.gem(x,67,4,B)
    for j in range(3):
        y=73+4*j;b(S[2],12-4*j,y,59+4*j,y+4,K,1);l(S[4],13-4*j,y+1,58+4*j,y+1)
    a.gem(36,10,8,G);a.gem(36,10,5,B)


def lantern(a):
    b,e,l,p=a.b,a.e,a.l,a.p
    e(None,11,2,21,14,K);e(None,12,3,20,13,G[3]);b(A[1],12,9,20,13,K)
    p(G[1],5,16,12,11,20,11,27,16,25,19,7,19,o=K)
    l(G[4],7,16,14,12,19,12);b(A[0],6,17,26,19,K)
    p(G[2],7,19,25,19,23,36,9,36,o=K);p(G[3],10,20,22,20,20,35,12,35)
    k=round(2*sin(a.t));h=round(2*cos(a.t))
    p(G[4],11,33,13,26,16+k,22+h,17,27,20,25,21,34)
    e(G[5],14+k,28+h,18+k,35)
    l(A[1],8,21,15,35,23,21);b(A[1],7,35,25,38,K);l(G[4],8,36,23,36)
    a.gem(16,41,4,G)


def panel(a):
    b,l=a.b,a.l
    for i,c in enumerate((K,A[1],G[3],G[1],S[0],T[2],T[0])):
        b(c,3+i,4+i,124-i,59-i,None,max(0,8-i))
    for x,u in [(9,1),(118,-1)]:
        for y,v in [(10,1),(53,-1)]:
            for i in range(3):
                l(G[3-i%2],x+u*(4+i),y+v*(14-i*4),x+u*(4+i),y+v*(4+i),x+u*(15-i*4),y+v*(4+i))
            a.gem(x,y,7,G);a.gem(x,y,4,T)
            a.flash(x+19*u,y+3*v,2,G[4])
    for y in (7,56):
        l(G[4],44,y,83,y)
        for x in (54,74):a.gem(x,y,3,G)
        a.gem(64,y,6,G);a.gem(64,y,4,T)


def coin(a):
    e,l=a.e,a.l
    w=round(10*abs(cos(a.t)))+1
    x=15+round(1.5*sin(a.t));d=30-x
    e(G[1],min(x,d)-w-1,2,max(x,d)+w+1,29,K)
    for y in range(6,27,4):l(G[3],d-w+1,y,d+w-1,y)
    e(G[3],x-w,3,x+w,28,G[2]);l(G[5],x-w//2,5,x+w//2,5)
    if w>=4:
        e(G[2],x-w+2,6,x+w-2,25,G[4]);k=max(1,(w-3)//2)
        for dy,c in [(1,G[0]),(0,G[4])]:a.p(c,x,8+dy,x+k,15+dy,x,22+dy,x-k,15+dy)
        l(G[5],x,9,x-k,15)
    else:l(G[5],x,6,x,24)
    a.flash(x+round(.7*w*cos(a.t)),6+round(4*(1-cos(a.t))),2+(a.f in (0,4)),G[5])


_DESIGNERS = {fn.__name__:fn for fn in (ranger,robot,fox,pine,inn,crystal,portal,lantern,panel,coin,iso_house)}


def draw(key, seed, phase):
    """Return one transparent RGBA cell. Phase wraps at 1; seed is local."""
    w,h,n,_=CAST[key]
    a=Pen((w,h),seed,phase%1 if n>1 else 0)
    _DESIGNERS[key](a)
    return a.img


def _preview():
    out=Image.new('RGB',(420,284),'#28273f')
    for key,x,y in [('inn',3,4),('iso_house',116,12),('pine',213,12),('portal',278,20),('robot',357,55),('panel',7,113),('lantern',146,121),('crystal',191,121),('coin',253,133),('fox',296,129),('ranger',364,113)]:
        cell=draw(key,27,0);out.paste(cell,(x,y),cell)
    for i in range(8):
        for key,x,y in [('ranger',3+i*52,177),('fox',i*52,238)]:
            cell=draw(key,27,i/8);out.paste(cell,(x,y),cell)
    out.resize((1260,852),Image.Resampling.NEAREST).save(Path(__file__).resolve().parents[1]/'examples'/'cast_test.png')


if __name__=='__main__':
    _preview()
