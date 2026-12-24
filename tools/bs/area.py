import json,os,csv,collections,urllib.request,time
P={}
for f in os.listdir('cells'):
    for x in json.load(open('cells/'+f)).get('data',[]):P[x['parcel_key']]=x
cnt=collections.Counter((r['gush'],r['chelka']) for r in csv.DictReader(open('../nat/bs.csv',encoding='utf-8-sig')))
A=collections.defaultdict(list)
for x in P.values():
    A[(x.get('stat_area')or{}).get('code')].append(x)
out=json.load(open('area.json')) if os.path.exists('area.json') else {}
for a,X in sorted(A.items(),key=lambda z:str(z[0])):
    if a is None: continue
    n=sum(cnt[(str(x['identity']['gush']),str(x['identity']['helka']))] for x in X)
    if n<10 or a not in (111,112,113,121,122,123,124,125,211,213,214,216,221,222,223,224,315,323,324,425): continue
    Y=[x for x in X if cnt[(str(x['identity']['gush']),str(x['identity']['helka']))]] ;Y.sort(key=lambda x:x['identity']['point']['lat']);p=Y[len(Y)//2]['identity']['point']
    if str(a) not in out:
        try:
            q=urllib.request.Request(f"https://nominatim.openstreetmap.org/reverse?lat={p['lat']}&lon={p['lon']}&format=json&zoom=17&accept-language=he",headers={'User-Agent':'neighborhood-map/1.0'})
            z=json.load(urllib.request.urlopen(q,timeout=12))['address'];out[str(a)]=[z.get('road'),z.get('neighbourhood'),z.get('quarter'),z.get('suburb')]
        except Exception as e: print(a,e); 
        time.sleep(1.2)
    st=collections.Counter(s for x in X for s in x['identity']['streets'])
    print(a,(X[0]['stat_area'] or {}).get('tat_rova'),'sales',n,round(p['lat'],4),round(p['lon'],4),out.get(str(a)),[s for s,_ in st.most_common(5)])
json.dump(out,open('area.json','w'),ensure_ascii=False)
print(len(P),'located sales',sum(cnt[(str(x['identity']['gush']),str(x['identity']['helka']))] for x in P.values()))
