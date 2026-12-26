"""Compare block marks in Windows (DirectWrite) with HarfBuzz: compare.py font.ttf"""
import random, re, subprocess, sys
sys.path[:0] = ['scripts', 'tests']
from shaping import Font; from attacks import A,parse; from verify_marks import texts
from pathlib import Path
path=str(Path(sys.argv[1]).resolve()); f=Font(path); tmp='build\\dw-'+Path(path).stem  # one set of files per font, so runs can overlap
R=[('a'+str(i),parse(s)[0]) for i,(_,_,s) in enumerate(A)]
rng=random.Random(1)
for k,v in texts().items():
    for j,t in enumerate(rng.sample(v,min(len(v),4))): R.append((f'{k}-{j}',t[:120]))
Path(tmp+'.tsv').write_text(''.join(f'{k}\t{t}\n' for k,t in R),'utf-8',newline='\n')
r=subprocess.run([str(Path('tests/dwrite/dw.exe').resolve()),path,tmp+'.tsv',tmp+'.png',tmp+'.txt','14'],capture_output=True,timeout=80); print(r.stdout[-200:],r.stderr[-200:])
d={}
for l in open(tmp+'.txt',encoding='utf-8'):
    p=l.rstrip('\n').split('\t'); d[p[0]]=[f.order[int(x)] for run in re.findall(r' (FALLBACK)?[LR]\[([^\]]*)\]',p[-1]) if not run[0] for x in re.findall(r'(\d+):',run[1])]
bad=0
for k,t in R:
    a=sorted(g for g in d.get(k,[]) if g.startswith('spoof.')); b=sorted(g for g,_ in f.names(t) if g.startswith('spoof.'))
    if a!=b:
        bad+=1
        if bad<14: print(k,t[:70],'DW',a[:6],'HB',b[:6])
print(len(R),'texts,',bad,'differ')
sys.exit(r.returncode!=0 or bad>len(R)*.05)
