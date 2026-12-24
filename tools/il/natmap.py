"""Backdrop for the all-of-Israel price map: coast, lakes and main roads from Natural Earth (public domain), plus where addresses are (150 m squares).
usage: natmap.py <folder with ne_10m_*.json> <il folder> <buildings/map-*.json folder> <out>"""
import json,sys,glob
from shapely.geometry import shape,box
from shapely.ops import unary_union
NE,IL,BS,OUT=sys.argv[1:5];B=box(31.5,28.6,39,34.6)
def load(n,f=lambda p:1):
    o=[]
    for x in json.load(open(f'{NE}/{n}.json'))['features']:
        g=x['geometry']
        if g and f(x['properties']):
            g=shape(g)
            if g.intersects(B): o.append((g.intersection(B),x['properties']))
    return o
E=lambda c:[[round(x*1e4),round(y*1e4)] for x,y in c]
def rings(g): return [E(p.exterior.coords) for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon']
def lines(g): return [E(l.coords) for l in getattr(g,'geoms',[g]) if l.geom_type=='LineString']
land=[r for g,_ in load('ne_10m_land') for r in rings(g)]
lake=[r for g,_ in load('ne_10m_lakes') for r in rings(g)]
road=[];
for g,p in load('ne_10m_roads'): road+=lines(g.simplify(.0008))
cells=set()
def add(la,lo): cells.add((round(la/.0014),round(lo/.0016)))
for f in glob.glob(IL+'/*.json'):
    for h in json.load(open(f))['h'].values():
        for p in h['pts']: add(p[2],p[3])
for f in glob.glob(BS+'/map-*.json')+[BS+'/buildings.json']:
    for b in json.load(open(f))['buildings']: add(b['lat'],b['lon'])
rows={}
for a,o in cells: rows.setdefault(a,[]).append(o)
c=[]
for a in sorted(rows):
    v=sorted(rows[a]);d=[v[0]]+[v[i]-v[i-1] for i in range(1,len(v))];c.append([a,*d])
json.dump({'land':land,'lake':lake,'road':road,'c':c},open(OUT,'w'),separators=(',',':'))
print('land',len(land),sum(map(len,land)),'lake',len(lake),'road',len(road),sum(map(len,road)),'cells',len(cells))
