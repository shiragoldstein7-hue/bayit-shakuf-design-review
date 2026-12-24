"""Streets, buildings, parks and water behind every sales map, from Overture Maps (OpenStreetMap and other open sources).
usage: pack.py <folder with segment/building/land_use/land/water .parquet from overture.py> <site folder> <out folder>
One file per sales file, same name: {area id: {o:[lon,lat], b:[[x,y,dx,dy..]], m:[building number of each address, -1 none], g, w, p, r:[[width class, line]]}}, whole numbers of 0.00001 degrees."""
import sys,json,glob,os,numpy as np,shapely,pyarrow.parquet as pq
from shapely import STRtree
from multiprocessing import Pool
SRC,SITE,OUT=sys.argv[1:4];os.makedirs(OUT,exist_ok=True)
def L(n,cols=()):
    T=pq.read_table(f'{SRC}/{n}.parquet',columns=['geometry','class',*cols]);return shapely.from_wkb(T['geometry'].to_numpy(zero_copy_only=False)),np.array(T['class'].to_pylist(),object)
bd,_=L('building');bd=bd[shapely.get_type_id(bd)==3]
sg,sc=L('segment')
K={'motorway':3,'trunk':3,'primary':3,'secondary':2,'tertiary':2,'residential':1,'living_street':1,'unclassified':1,'service':0}
PATH={'pedestrian','path','footway','steps','cycleway'}
k=np.array([K.get(c,-1 if c in PATH else -2) for c in sc]);sg,k=sg[k>-2],k[k>-2]
def poly(g): g,i=shapely.get_parts(g,return_index=True);return g[shapely.get_type_id(g)==3]
lu,lc=L('land_use');ld,dc=L('land');wt,wc=L('water')
gr=np.concatenate([poly(lu[np.isin(lc,['park','garden','playground','grass','recreation_ground','pitch','village_green','dog_park','nature_reserve','cemetery'])]),poly(ld[np.isin(dc,['forest','wood','grassland','grass','scrub'])])]);wt=poly(wt)
TB,TS,TG,TW=[STRtree(x) for x in (bd,sg,gr,wt)]
def enc(g,o):
    c=np.round((shapely.get_coordinates(g)-o)*1e5).astype(int);d=np.vstack([c[:1],np.diff(c,axis=0)]);d=d[np.r_[True,(d[1:]!=0).any(axis=1)]];return d.ravel().tolist()
def hood(P):
    P=np.array(P,float);o=np.round(P.mean(axis=0),5);kx=.0000105;ky=.000009
    # only what is near an address: 130 m for buildings, 300 m for streets
    c=np.unique(np.round(P/[.0006,.0005]),axis=0)*[.0006,.0005]
    near=shapely.union_all(shapely.box(*(c-[160*kx,160*ky]).T,*(c+[160*kx,160*ky]).T));far=shapely.union_all(shapely.box(*(c-[320*kx,320*ky]).T,*(c+[320*kx,320*ky]).T));far=shapely.simplify(far,.0002)
    shapely.prepare(near);shapely.prepare(far)
    B=np.sort(TB.query(near,predicate='intersects'));b=bd[B];m=[-1]*len(P)
    if len(b):
        pt=shapely.points(P);t=STRtree(b);i,j=t.query_nearest(pt,max_distance=.0002,all_matches=False)
        for x,y in zip(i,j): m[x]=int(y)
    bs=shapely.simplify(b,.000012);keep=[];num={}
    A=shapely.area(b)/(kx*ky);used=set(m)
    for x in range(len(b)):
        if A[x]>=35 or x in used: num[x]=len(keep);keep.append(enc(shapely.get_exterior_ring(bs[x]),o)[:-2])
    r=[];p=[]
    s=TS.query(far,predicate='intersects');q=shapely.intersection(sg[s],far)
    for g,kk in zip(shapely.simplify(q,.00002),k[s]):
        for l in shapely.get_parts(g):
            if shapely.get_type_id(l)!=1 or shapely.is_empty(l) or (kk<1 and shapely.length(l)<.0002): continue
            (p.append(enc(l,o)) if kk<0 else r.append([int(kk),enc(l,o)]))
    def area(T,G):
        q=shapely.simplify(shapely.intersection(shapely.make_valid(G[T.query(far,predicate='intersects')]),far),.00003);return [enc(shapely.get_exterior_ring(x),o) for x in shapely.get_parts(q) if shapely.get_type_id(x)==3 and shapely.area(x)>2e-8]
    return {'o':[round(float(x),5) for x in o],'b':keep,'m':[num.get(x,-1) if x>=0 else -1 for x in m],'g':area(TG,gr),'w':area(TW,wt),'p':p,'r':r}
def one(f):
    n=os.path.basename(f);d=json.load(open(f))
    if 'h' in d: o={h:hood([[p[3],p[2]] for p in v['pts']]) for h,v in d['h'].items() if v['pts']}
    else: o=hood([[b['lon'],b['lat']] for b in d['buildings']]);n='bs-'+n[4:]
    json.dump(o,open(f'{OUT}/{n}','w'),separators=(',',':'));H=[o] if 'o' in o else o.values()
    return n,os.path.getsize(f'{OUT}/{n}'),sum(len(h['b']) for h in H),sum(len(h['m']) for h in H),sum(x>=0 for h in H for x in h['m'])
if __name__=='__main__':
    F=glob.glob(SITE+'/il/'+(sys.argv[4] if len(sys.argv)>4 else '*.json'))+([] if len(sys.argv)>4 else glob.glob(SITE+'/map-*.json'))
    with Pool(4) as pl: R=list(pl.imap_unordered(one,F))
    print(len(R),'MB',sum(r[1] for r in R)/1e6,'max',max((r[1],r[0]) for r in R),'buildings',sum(r[2] for r in R),'addresses',sum(r[3] for r in R),'on a building',sum(r[4] for r in R))
