"""Real roads, streets, parks, water and town shapes for the map of Israel at every zoom, from Overture Maps.
usage: tiles.py <folder with the .parquet files from overture.py> <site folder> <out folder, e.g. site/tl>
m-<n>.json: 0.4 degree squares for middle zooms (main roads, town shapes, big parks, water). s-<n>.json: 0.1 degree squares with every street.
files.json: {m:{square:n}, s:{square:n}}, square = "x,y" counted in steps of 0.1 or 0.4 degrees. Lines are a start point and then steps, in 0.00001 degrees from the square's corner."""
import sys,json,os,math,collections,numpy as np,shapely,pyarrow.parquet as pq
from shapely import STRtree
from multiprocessing import Pool
SRC,SITE,OUT=sys.argv[1:4];os.makedirs(OUT,exist_ok=True)
def L(n):
    T=pq.read_table(f'{SRC}/{n}.parquet',columns=['geometry','class']);return shapely.from_wkb(T['geometry'].to_numpy(zero_copy_only=False)),np.array(T['class'].to_pylist(),object)
sg,sc=L('segment');K={'motorway':3,'trunk':3,'primary':3,'secondary':2,'tertiary':2,'residential':1,'living_street':1,'unclassified':1}
k=np.array([K.get(c,-1) for c in sc]);big=np.array([c in('motorway','trunk','primary','secondary') for c in sc]);sg,big,k=sg[k>0],big[k>0],k[k>0]
def poly(g): g=shapely.get_parts(g);return g[shapely.get_type_id(g)==3]
lu,lc=L('land_use');ld,dc=L('land');wt,wc=L('water')
gr=np.concatenate([poly(lu[np.isin(lc,['park','garden','recreation_ground','village_green','nature_reserve','cemetery','pitch','grass'])]),poly(ld[np.isin(dc,['forest','wood'])])]);wt=poly(wt)
bd=pq.read_table(f'{SRC}/building.parquet',columns=['geometry'])['geometry'].to_numpy(zero_copy_only=False);bc=shapely.from_wkb(bd);b=shapely.bounds(bc);bc=(b[:,:2]+b[:,2:])/2;del bd,b
KX,KY=1/94500,1/111320;G=np.array([50*KX,50*KY]);cells,cn=np.unique(np.floor(bc/G).astype(int),axis=0,return_counts=True);cp=(cells+.5)*G
TS,TG,TW,TC=STRtree(sg),STRtree(gr),STRtree(wt),STRtree(shapely.points(cp))
def enc(g,o):
    c=np.round((shapely.get_coordinates(g)-o)*1e5).astype(int);d=np.vstack([c[:1],np.diff(c,axis=0)]);d=d[np.r_[True,(d[1:]!=0).any(axis=1)]];return d.ravel().tolist()
def rings(q,o,mn): 
    r=[]
    for x in shapely.get_parts(q):
        if shapely.get_type_id(x)!=3 or shapely.area(x)<mn: continue
        r.append(enc(shapely.get_exterior_ring(x),o)[:-2]);r+=[enc(h,o)[:-2] for h in shapely.get_rings(x)[1:] if shapely.area(shapely.polygons(h))>mn]
    return r
def lines(s,bx,tol,o):
    out=[]
    for kk in(1,2,3):
        z=s[k[s]==kk]
        if not len(z): continue
        q=shapely.intersection(sg[z],bx);q=shapely.get_parts(q);q=q[shapely.get_type_id(q)==1]
        if not len(q): continue
        q=shapely.simplify(shapely.get_parts(shapely.line_merge(shapely.multilinestrings(q))),tol)
        out.append([kk,[enc(x,o) for x in q if shapely.length(x)>tol*2]])
    return out
def tile(a):
    lv,x,y=a;st=.4 if lv=='m' else .1;o=np.array([x*st,y*st]);bx=shapely.box(o[0]-1e-4,o[1]-1e-4,o[0]+st+1e-4,o[1]+st+1e-4);m=lv=='m';tol=.00012 if m else .00003
    s=TS.query(bx,predicate='intersects');s=s[big[s]] if m else s
    area=lambda T,g,mn:rings(shapely.simplify(shapely.intersection(shapely.union_all(shapely.make_valid(g[i])),bx),tol) if len(i:=(lambda j:j[shapely.area(g[j])>mn])(T.query(bx,predicate='intersects'))) else shapely.box(0,0,0,0),o,mn)
    big_=shapely.buffer(bx,.003);c=TC.query(big_,predicate='intersects');c=c[cn[c]>=2] if m else c;t=[]
    if len(c):
        # town shape: 50 m squares that hold buildings, joined and rounded
        u=shapely.union_all(shapely.box(*(cp[c]-G*.52).T,*(cp[c]+G*.52).T));u=shapely.buffer(shapely.buffer(u,.0009,quad_segs=3),-.0006,quad_segs=3);t=rings(shapely.simplify(shapely.intersection(u,bx),tol),o,2e-6 if m else 4e-7)
    return a,json.dumps({'t':t,'g':area(TG,gr,3e-6 if m else 1.5e-7),'w':area(TW,wt,1e-6 if m else 1e-7),'r':lines(s,bx,tol,o)},separators=(',',':'))
if __name__=='__main__':
    P=[[v[1],v[0]] for v in json.load(open(SITE+'/prices.json')).values()]+[[h[1],h[0]] for v in json.load(open(SITE+'/prices.json')).values() for h in v[3].values()];P=np.array(P)
    J=set()
    for lv,st,r in(('m',.4,.12),('s',.1,.045)):
        for p in P:
            for dx in(-r,0,r):
                for dy in(-r,0,r): J.add((lv,math.floor((p[0]+dx)/st+1e-9),math.floor((p[1]+dy)/st+1e-9)))
    with Pool(4) as pl: R=list(pl.imap_unordered(tile,sorted(J),chunksize=2))
    ix={'m':{},'s':{}}
    for lv in 'ms':
        n=0;z=9e9;o={}
        def save():
            if o: open(f'{OUT}/{lv}-{n}.json','w').write('{'+','.join(f'"{a}":{b}' for a,b in o.items())+'}')
        for (l,x,y),s in sorted((r for r in R if r[0][0]==lv),key=lambda r:(r[0][2]//2,r[0][1]//2,r[0])):
            if z+len(s)>830000: save();n+=1;z=0;o={}
            o[f'{x},{y}']=s;z+=len(s);ix[lv][f'{x},{y}']=n
        save();print(lv,len(ix[lv]),'squares',n,'files',sum(len(s) for r,s in R if r[0]==lv)/1e6,'MB; biggest',max(len(s) for r,s in R if r[0]==lv))
    json.dump(ix,open(OUT+'/files.json','w'),separators=(',',':'))
