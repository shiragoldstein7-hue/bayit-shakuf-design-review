# Beit Shemesh: drops GovMap copies of a sale dated one day early (see day_off in tools/il/build.py). Run after build2.py, on site/sales-*.json; safe to run twice.
import csv,json,glob,os,collections,datetime as dt
H=os.path.dirname(os.path.abspath(__file__));S=H+'/../../site';TAX=os.environ.get('TAX',H+'/../tax')
D=lambda d:dt.date(d//10000,max(1,d//100%100),max(1,d%100)).toordinal();f=lambda x:float(x or 0)
T=set()
for p in(TAX+'/2610.csv',TAX+'/0.csv'):
    for r in csv.DictReader(open(p,encoding='utf-8-sig')):
        d=r['deal_date']
        if len(d)==10 and f(r['deal_amount'])>0:
            a=f(r['deal_amount']);o=D(int(d[6:]+d[3:5]+d[:2]))
            for v in{round(a/1000),round(a/(f(r['portion']) or 1)/1000)}: T.add((r['gush']+'-'+r['chelka'],o,v))
tot=0
for p in sorted(glob.glob(S+'/sales-*.json')):
    j=json.load(open(p));R=j['rows'];L=collections.defaultdict(list);par=lambda r:r[8].rsplit('-',1)[0];g=lambda r,i:r[i] if len(r)>i else 0
    tx=lambda r:any((par(r),D(r[0]),round(r[6]/1000)+k) in T for k in(-1,0,1))
    for i,r in enumerate(R): L[(par(r),D(r[0]))].append(i)
    ok=lambda a,b:all(not a[x] or not b[x] or abs(a[x]-b[x])<1 for x in(4,5)) and (not j['flo'][g(a,14)] or not j['flo'][g(b,14)] or g(a,14)==g(b,14))
    used=set();gone=set()
    for i in sorted(range(len(R)),key=lambda i:-R[i][0]):
        r=R[i]
        if tx(r): continue
        c=[q for q in L.get((par(r),D(r[0])+1),()) if q not in used and q not in gone and abs(R[q][6]-r[6])<=1000 and (tx(R[q]) or ok(R[q],r))]
        if not c: continue
        q=min(c,key=lambda q:(not ok(R[q],r),R[q][1:3]!=r[1:3],q));used.add(q);gone.add(i);b=R[q]
        if b[1]<0 and r[1]>=0: b[1],b[2]=r[1],r[2]
        for x in(4,5):
            if not b[x]: b[x]=r[x]
        if g(r,14) and not j['flo'][g(b,14)]:
            while len(b)<15: b.append(0)
            b[14]=r[14]
    j['rows']=[r for i,r in enumerate(R) if i not in gone];tot+=len(gone);print(os.path.basename(p),len(R),'->',len(j['rows']))
    if gone: json.dump(j,open(p,'w'),ensure_ascii=False,separators=(',',':'))
print('dropped',tot)
