import json,os,csv,collections,math,subprocess,time
O={}
for fn in os.listdir('own'):
    for x in json.load(open('own/'+fn))['features']: O[x['id']]=x
P=set()
for fn in os.listdir('cells'):
    for x in json.load(open('cells/'+fn)).get('data',[]): i=x['identity'];P.add(f"{i['gush']}/{i['helka']}")
S=collections.Counter(r['gush']+'/'+r['chelka'] for r in csv.DictReader(open('../nat/bs.csv',encoding='utf-8-sig')))
def cen(x):
    g=x['geometry'];r=g['coordinates'][0] if g['type']=='Polygon' else max((a[0] for a in g['coordinates']),key=len);return sum(p[1] for p in r)/len(r),sum(p[0] for p in r)/len(r)
M=[(k,cen(O[k])) for k in S if k in O and k not in P];print('sold lots missing lookup',len(M),'sales',sum(S[k] for k,_ in M),flush=True)
KX=111320*math.cos(math.radians(31.73));q=0;bad=0
while M and q<70:
    best=max((c for _,c in M),key=lambda c:sum(math.hypot((c[0]-d[0])*111320,(c[1]-d[1])*KX)<200 for _,d in M))
    f=f'cells/{best[0]:.5f}_{best[1]:.5f}_f.json';t=time.time();q+=1
    r=subprocess.run(['curl','-s','-m','40','-A','Mozilla/5.0 (compatible; neighborhood-map/1.0)','-w','\n%{http_code}',f'https://www.over.org.il/api/nadlan/lookup?lat={best[0]:.6f}&lon={best[1]:.6f}&radius_m=220&limit=200&fields=identity,point,streets,addresses,stat_area'],capture_output=True,text=True);b,c=r.stdout.rsplit('\n',1)
    if c!='200':
        bad+=1;print('busy',c,b[:120],flush=True)
        if c!='503' or bad>2: break
        time.sleep(30);continue
    open(f,'w').write(b)
    got={f"{x['identity']['gush']}/{x['identity']['helka']}" for x in json.loads(b)['data']}
    n=len(M);M=[(k,d) for k,d in M if k not in got and math.hypot((best[0]-d[0])*111320,(best[1]-d[1])*KX)>=60];print(q,n,'->',len(M),flush=True);time.sleep(max(1,4.5-(time.time()-t)))
print('left',len(M))
