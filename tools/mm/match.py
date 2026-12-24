import shapefile,json,os,collections,warnings,sys;warnings.filterwarnings('ignore')
from shapely.geometry import shape,Polygon;from shapely.strtree import STRtree;from shapely.ops import transform
from pyproj import Transformer
from statistics import median
T=Transformer.from_crs(2039,4326,always_xy=True).transform;TB=Transformer.from_crs(4326,2039,always_xy=True).transform
P=[]
for s in shapefile.Reader('zip/Projects/Projects_view.shp',encoding='utf8').iterShapeRecords():
    r=s.record
    if r['LamasCode']==2610: P.append((r['ActiveProj'],r['Marketin_1'],r['ProviderNa'],r['PriceForMe'],r['HousingUni'],r['Neighborho'],shape(s.shape).buffer(0)))
print(collections.Counter((p[1],p[5]) for p in P))
O={}
for fn in sorted(os.listdir('../bs/own')):
    for x in json.load(open('../bs/own/'+fn))['features']: O[x['id']]=transform(TB,shape(x['geometry'])).buffer(0)
M={}
for k,g in O.items():
    if g.area<30: continue
    b=max(P,key=lambda p:p[6].intersection(g).area if p[6].intersects(g) else 0);f=b[6].intersection(g).area/g.area
    if f>.5: M[k]=(round(f,2),b[0],b[1],b[2],b[3])
json.dump(M,open('match.json','w'),ensure_ascii=False);print('lots matched',len(M))
for h in('hey','dalet','gimel','alef','center','kneh','beis'):
    L=collections.defaultdict(list)
    for e in json.load(open(f'../bs/out/sales-{h}.json'))['rows']:
        if e[7]==2 and e[5]>=40 and e[0]>20170000: L['-'.join(e[8].split('-')[:2])].append((e[6]/e[5],e[0]//10000,e[5]))
    inn=[(k,len(v),round(median(x for x,*_ in v)),round(min(v)[0]),round(max(v)[0]),M[k.replace('-','/')][4],M[k.replace('-','/')][1]) for k,v in L.items() if k.replace('-','/') in M]
    out=[(k,len(v),round(median(x for x,*_ in v)),min(y for _,y,_ in v),max(y for _,y,_ in v)) for k,v in L.items() if k.replace('-','/') not in M]
    print('\n',h,'IN lots',len(inn),'sales',sum(x[1] for x in inn));print(sorted(inn,key=lambda x:-x[1])[:16]);print(' OUT lots',len(out),'sales',sum(x[1] for x in out),sorted(out,key=lambda x:-x[1])[:16])
    H=lambda s:sorted(collections.Counter(int(x//2000*2) for x in s).items())
    print(' hist IN',H([x for k,v in L.items() if k.replace('-','/') in M for x,*_ in v]),'\n hist OUT',H([x for k,v in L.items() if k.replace('-','/') not in M for x,*_ in v]))
