import json,sys,urllib.request,time
rid,out=sys.argv[1:3];R=[];o=0
while 1:
    q=urllib.request.Request(f'https://data.gov.il/api/3/action/datastore_search?resource_id={rid}&limit=32000&offset={o}',headers={'User-Agent':'Mozilla/5.0 (compatible; neighborhood-map/1.0)'})
    d=json.load(urllib.request.urlopen(q,timeout=60))['result'];R+=d['records'];o+=len(d['records'])
    if not d['records'] or o>=d['total']: break
    time.sleep(3)
json.dump(R,open(out,'w'),ensure_ascii=False);print(out,len(R),d['total'],R[0],R[len(R)//2])
