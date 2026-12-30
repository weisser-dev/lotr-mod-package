#!/usr/bin/env python3
"""headpoint.py OUT_RACES [NAME ...]     skeleton models with the head point of the figure (default: every figure 1.10 x its hero or taller)

The character menu (GUI element PaperDoll, witn.exe rva 0x6112a0 and 0x6131f0) draws a copy of the hero with
scale = element height * constant / z of the hard point "head_center", read as stored in the skeleton MODEL of the slot (no bone,
no animation). So every figure is scaled as if it had the head height of the original hero and a tall one sticks out at the top.
Checked against pictures (1280x720): feet at y 690, top at y 690 - 528 * height / z.

Below the work folder WITN_WORK (default: the current folder): work5/out/<Name>-<slot>-hand/ (the figures) and
sklmodel/<warrior|ranger|mage>.mdl (the original skeleton model of each slot, from your own game).
Fix: head_center (with line_of_sight) and head_top get the place they have on the figure: fitted head bone + ratio * (point - hero head bone)."""
import sys,glob,os,struct,zlib,hashlib
sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))]
from hand import skl,hero,chain
from anim5 import R
import export3d
W=R+'work5/out/'
def rows(slot):   # hard points of the slot's original skeleton model (WITN_WORK/sklmodel/<slot>.mdl) named head_center / head_top
    d=open(R+'sklmodel/%s.mdl'%slot,'rb').read(); m=struct.unpack_from('<I',d,16)[0]; u=lambda o:struct.unpack_from('<I',d,o)[0]
    t=m+u(m+0xec); n=struct.unpack_from('<H',d,m+0x13c)[0]; r=[]
    for i in range(n):
        o=t+116*i; pn=u(o+112); pp=u(o+108); names=[]
        for k in range(pn): z=m+u(m+pp+8*k+4); names.append(d[z:d.find(b'\0',z)])
        if b'head_center' in names or b'head_top' in names: r.append((o,names,struct.unpack_from('<i',d,o)[0],struct.unpack_from('<12f',d,o+48)))
    return r
from campivot import FIGURES
REL={'warrior':'dwarf/skeleton/_bin/pc64/skeleton','ranger':'male_skeleton/human_skel_model/_bin/pc64/human_skel_model','mage':'female_skeleton/elf_skel_model/_bin/pc64/elf_skel_model'}
H=zlib.crc32(b'bip01 head')
def top(folder):
    m=export3d.Model(open(glob.glob(folder+'/*.s2.mdl')[0],'rb').read()); z=0
    for s in m.visible_slots():
        me=m.meshes[s]
        if me: vb=m.vbs[me['vb']]; z=max([z]+[struct.unpack_from('<3f',m.d,vb['start']+i*vb['stride'])[2] for i in range(vb['count'])])
    return z
def main(out,names):
    for f in FIGURES:
        slot=next(s for s in REL if os.path.isdir(W+f+'-'+s+'-hand')); src=W+f+'-'+slot+'-hand'; sk,he=skl(src+'/skeleton.s2.skl'),hero(slot)
        p=chain(sk,{},sk.by_hash[H],0)[1]; q=chain(he,{},he.by_hash[H],0)[1]; k=p[2]/q[2]
        if (f not in names) if names else k<1.10: continue
        d=bytearray(open(R+'sklmodel/%s.mdl'%slot,'rb').read()); old=bytes(d); z={}
        for o,n,b,m in rows(slot):
            assert b==he.by_hash[H]
            for r in range(3): struct.pack_into('<f',d,o+48+16*r+12,p[r]+k*(m[4*r+3]-q[r]))
            z[n[0].decode()]=(m[11],p[2]+k*(m[11]-q[2]))
        dst='%s/%s/%s/res/characters/players/%s.s2.mdl'%(out,slot,f,REL[slot]); os.makedirs(os.path.dirname(dst),exist_ok=True); open(dst,'wb').write(d)
        a,c=z['head_center']; t=top(src)
        print('%-20s %-8s head_center %.2f -> %.2f, menu top y %4d -> %3d, %d bytes, %s'%(f,slot,a,c,690-528*t/a,690-528*t/c,sum(x!=y for x,y in zip(d,old)),hashlib.md5(d).hexdigest()))
if __name__=='__main__': main(sys.argv[1],sys.argv[2:])
