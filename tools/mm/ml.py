exec(open('split.py').read().split("for p in P[:6]")[0])
from shapely.geometry import Point
R={x['ProjectId']:x for x in json.load(open('7c8255d0-49ef-49db-8904-4cf917586031.json'))['result']['records']}
for fn in sorted(os.listdir('../bs/cells')):
    for x in json.load(open('../bs/cells/'+fn)).get('data',[]):
        i=x['identity'];k=f"{i['gush']}/{i['helka']}"
        if k in O or k in M or not i.get('point'): continue
        q=Point(*TB(i['point']['lon'],i['point']['lat']))
        for p in P:
            if p[6].contains(q): M[k]=(0,p[0],p[1],p[2],p[3]);break
out={}
for k,m in M.items():
    q=LP.get(m[1]) or m[4]
    out[k]=[round(q) if q else 0,(R[m[1]]['ProviderName'] if m[1] in R else m[3]).strip()]
json.dump(out,open('../bs/ml.json','w'),ensure_ascii=False);print(len(out),'no price',sum(not v[0] for v in out.values()),collections.Counter(k.split('/')[0] for k in out))
