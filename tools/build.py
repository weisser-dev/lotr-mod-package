#!/usr/bin/env python3
"""build.py [NAME ...] [--slot S] [--kind plain|fit] [--tag T] [--fit "SKLSCALE OPTIONS"] [--anims] [--pre FACTOR]
(OWN in the --fit text stands for the figure's own skeleton; --pre makes model and own skeleton smaller first)
Builds out/<Name>-<slot>-<plain|fit>[-T]/ (model; for fit also the skeleton) and a preview package pkg/<same>
(idle pose of the slot). --anims also writes the whole animation set of a fitted variant.
The commands go to out/<...>/COMMANDS.txt.
All folders are below WITN_WORK/work4 (WITN_WORK: see figures.py; default: the current folder)."""
import os, subprocess, sys, shutil, shlex, re
from concurrent.futures import ThreadPoolExecutor
if __name__ == '__main__' and {'-h', '--help'} & set(sys.argv[1:]): print(__doc__); raise SystemExit(0)
H = os.path.dirname(os.path.abspath(__file__))
def tool(*p): return shlex.quote(os.path.join(H, *p))
A = os.path.abspath(os.path.join(os.environ.get('WITN_WORK', os.getcwd()), 'work4'))
os.makedirs(A + '/t', exist_ok=True); os.chdir(A); sys.path[:0] = [H, os.path.join(H, '..', 'hero-editor')]
import figures as F
import export3d
def sh(cmd, log=None, ok=False):
    if log is not None: log.append(cmd)
    r = subprocess.run(shlex.split(cmd), capture_output=True, text=True)
    if r.returncode and not ok: raise RuntimeError(cmd + '\n' + r.stdout[-500:] + r.stderr[-1500:])
    return r.stdout
def steps(path, slot):
    m = export3d.Model(open(path, 'rb').read())
    n, out = max(m.slots, F.COUNT[slot]), []
    for s in m.visible_slots():
        if s < F.COUNT[slot] and s not in F.VIS[slot]:
            out.append('%d+%d' % (s, n)); n += 1
    return ','.join(out)
RES = '--res ../../preview3d/work/res --res res'
def build(name, slot, kind, tag='', fit='', anims=False, pre=''):
    people, mdl, own, ropt, _ = F.FIG[name]
    v = '-'.join(x for x in (name, slot, kind, tag) if x); o = 'out/' + v; log = []
    try:
        shutil.rmtree(o, ignore_errors=True); os.makedirs(o)
        hs, an, _ = F.SLOT[slot]; skl = F.hero_skl(slot); a = '../work3/anim/%s/character_select/_bin/pc64/character_select.s2.anim' % an
        if pre:
            sh('python3 -I %s %s t/%s.pre.mdl %s' % (tool('mdlscale.py'), mdl, v, pre), log)
            sh('python3 -I %s %s t/%s.pre.skl --scale %s --ground keep' % (tool('sklscale.py'), own, v, pre), log)
            mdl, own = 't/%s.pre.mdl' % v, 't/%s.pre.skl' % v
            fit = fit.replace('OWN', own)
        fit = fit.replace('OWN', own)
        if kind == 'fit':
            sh('python3 -I %s %s %s/skeleton.s2.skl %s' % (tool('sklscale.py'), skl, o, fit or '--fit ' + own), log)
            rep = sh('python3 -I %s --check %s %s/skeleton.s2.skl' % (tool('sklscale.py'), skl, o))
            sh('python3 -I %s %s %s/skeleton.s2.skl %s t/%s.anim' % (tool('animscale.py'), skl, o, a, v))
            skl, a = o + '/skeleton.s2.skl', 't/%s.anim' % v
        sh('python3 -I %s %s %s %s t/%s.mdl %s' % (tool('refit.py'), mdl, own, skl, v, ropt), log)
        st = steps('t/%s.mdl' % v, slot)
        if st: sh('python3 -I %s t/%s.mdl %s/%s.s2.mdl %s' % (tool('slots.py'), v, o, name, st), log)
        else: sh('cp t/%s.mdl %s/%s.s2.mdl' % (v, o, name), log)
        chk = sh('python3 -I %s check %s/%s.s2.mdl' % (tool('meshtool.py'), o, name), ok=True)
        chk = [l for l in chk.splitlines() if l and not l.startswith('ok') and 'inside the bounds' not in l and 'every vertex is used' not in l]
        if anims and kind == 'fit':
            sh('python3 -I %s %s %s/skeleton.s2.skl ../work3/anim/%s %s/animations' % (tool('animscale.py'), F.hero_skl(slot), o, an, o), log)
        # draw without the hero slots that the game may hide: the copies stand in for them
        hidden = ','.join(str(s) for s in range(F.COUNT[slot]) if s not in F.VIS[slot])
        r = sh('python3 -I %s export %s/%s.s2.mdl pkg/%s %s --skl %s --anim %s --name %s --skip %s --frames 1'
               % (tool('..', 'hero-editor', 'export3d.py'), o, name, v, RES, skl, a, name, hidden))
        open(o + '/COMMANDS.txt', 'w').write('# in %s\n' % A + '\n'.join(log) + '\n')
        for f in ('t/%s.pre.mdl' % v, 't/%s.pre.skl' % v, 't/%s.mdl' % v, 't/%s.anim' % v):
            if os.path.exists(f): os.remove(f)
        return v + ' ok ' + ' | '.join(chk) + ' ' + ' '.join(l for l in r.splitlines() if 'not ' in l)
    except Exception as e:
        return v + ' FAILED ' + str(e)
def own(name):
    _, mdl, skl, ropt, _ = F.FIG[name]
    try:
        if '--hide' in ropt: 
            sh('python3 -I %s hide %s t/%s-own.mdl %s --lods' % (tool('meshtool.py'), mdl, name, re.search(r'--hide (\S+)', ropt)[1])); mdl = 't/%s-own.mdl' % name
        r = sh('python3 -I %s export %s pkg/%s-own %s --name %s' % (tool('..', 'hero-editor', 'export3d.py'), mdl, name, RES, name))
        return name + '-own ok ' + ' '.join(l for l in r.splitlines() if 'not ' in l)
    except Exception as e: return name + ' own FAILED ' + str(e)
if __name__ == '__main__':
    a = sys.argv[1:]; opt = {'--slot': '', '--kind': '', '--tag': '', '--fit': '', '--pre': ''}
    for k in opt:
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    an = '--anims' in a; a = [x for x in a if x != '--anims']
    jobs = []
    with ThreadPoolExecutor(8) as ex:
        for n in a or F.FIG:
            if not opt['--tag'] and not an: jobs.append(ex.submit(own, n))
            for s in F.FIG[n][4]:
                if opt['--slot'] in ('', s):
                    for k in ('plain', 'fit'):
                        if opt['--kind'] in ('', k): jobs.append(ex.submit(build, n, s, k, opt['--tag'], opt['--fit'], an, opt['--pre']))
        for j in jobs: print(j.result(), flush=True)
