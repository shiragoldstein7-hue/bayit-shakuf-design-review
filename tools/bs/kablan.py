# Beit Shemesh: marks homes sold while the builder was still selling in that building as new (see runs.py in tools/il). Run after dayoff.py, on site/sales-*.json; safe to run twice.
import json,glob,os,sys,collections,datetime as dt
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H+'/../il')
from runs import builder_runs
D=lambda d:dt.date(d//10000,max(1,d//100%100),max(1,d%100)).toordinal();tot=0
F={p:json.load(open(p)) for p in sorted(glob.glob(H+'/../../site/sales-*.json'))};L=collections.defaultdict(list)
for p,j in F.items():
    for r in j['rows']:
        if r[7]>0: L[r[8].rsplit('-',1)[0]].append(r)
for v in L.values():
    e=builder_runs([(D(r[0]),(r[8],r[5]),r[7] in(2,4,5)) for r in v])
    if not e: continue
    first={}
    for r in sorted(v,key=lambda r:r[0]):
        u=(r[8],r[5]);d=D(r[0]);f=first.setdefault(u,d)
        if r[7]==3 and any(a<=d<=b for a,b in e) and d-f<365 and not(len(r)>13 and r[13]): r[7]=2;tot+=1
for p,j in F.items(): json.dump(j,open(p,'w'),ensure_ascii=False,separators=(',',':'))
print('now marked new',tot)
