import json,math,os,subprocess,time,sys
B='https://www.over.org.il/api/nadlan/lookup';UA='Mozilla/5.0 (compatible; neighborhood-map/1.0)'
KX=111320*math.cos(math.radians(31.73));MAXQ=int(sys.argv[1]);q=0;todo=[]
S=1000
la=31.688
while la<31.768:
    lo=34.962
    while lo<35.022: todo.append((la+S/2/111320,lo+S/2/KX,S));lo+=S/KX
    la+=S/111320
while todo:
    la,lo,s=todo.pop(0);f=f'cells/{la:.5f}_{lo:.5f}_{int(s)}.json'
    if not os.path.exists(f):
        if q>=MAXQ: print('budget reached, left',len(todo)+1);break
        q+=1;t=time.time()
        r=subprocess.run(['curl','-s','-m','40','-A',UA,'-w','\n%{http_code}',f'{B}?lat={la:.6f}&lon={lo:.6f}&radius_m={s*.7072:.0f}&limit=200&fields=identity,point,streets,addresses,stat_area'],capture_output=True,text=True)
        b,c=r.stdout.rsplit('\n',1)
        if c!='200': print('stop',c,b[:300]);break
        open(f,'w').write(b);time.sleep(max(0,3.3-(time.time()-t)))
    d=json.load(open(f));n=len(d.get('data',[]))
    if q<3: print(list(d)[:6],n,len(open(f).read()),flush=True)
    if n>=200 and s>150:
        for a in(-1,1):
            for b in(-1,1): todo.append((la+a*s/4/111320,lo+b*s/4/KX,s/2))
P=set()
for f in os.listdir('cells'):
    for x in json.load(open('cells/'+f)).get('data',[]): P.add(x.get('parcel_key'))
print('queries',q,'parcels',len(P))
