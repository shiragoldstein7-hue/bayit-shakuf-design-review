import warnings,sys,io,contextlib;warnings.filterwarnings('ignore')
src=open('match.py').read().split("json.dump(M,open")[0];exec(src)
LP={x['ProjectId']:float(x['PriceForMeter'].replace(',',''))*1.17 for x in json.load(open('7c8255d0-49ef-49db-8904-4cf917586031.json'))['result']['records'] if x['PriceForMeter']}
for p in P[:6]: print(p[0],p[3],LP.get(p[0]))
U=[(k,max((p[6].intersection(g).area/g.area for p in P if p[6].intersects(g)),default=0)) for k,g in O.items() if k in('34281/131','34281/94','80033/4','34281/338','34281/339','34580/59','34281/353','34281/354','34580/62','34583/20','34579/56')]
print('partial overlap',[(k,round(f,2)) for k,f in U])
import math
yr=collections.defaultdict(list);sizes=collections.defaultdict(list);H=collections.defaultdict(collections.Counter);bp=collections.defaultdict(list)
for h in('hey','dalet'):
    for e in json.load(open(f'../bs/out/sales-{h}.json'))['rows']:
        k='/'.join(e[8].split('-')[:2])
        if e[7]==2 and e[5]>=40 and k in M:
            q=M[k][4] or LP.get(M[k][1])
            if not q: continue
            r=e[6]/e[5]/q;H[h][int(r*20)/20]+=1;yr[(h,e[0]//10000)].append(r);bp[(h,M[k][1])].append((r,e[5]))
for h in H: print(h,sorted(H[h].items()))
for k,v in sorted(yr.items()): v.sort();print(k,len(v),[round(v[int(len(v)*q)],2) for q in(.05,.25,.5,.75,.95)])
for k in sorted(bp,key=lambda k:-len(bp[k]))[:8]:
    v=sorted(bp[k]);print(k,len(v),[(round(r,2),int(m)) for r,m in v[::max(1,len(v)//28)]])
