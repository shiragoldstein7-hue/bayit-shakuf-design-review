import shapefile,zipfile,collections,pickle,json,urllib.request,math,sys
from pyproj import Transformer
Z=sys.argv[1];n=[i.filename for i in zipfile.ZipFile(Z).infolist()];print(n)
import io
z=zipfile.ZipFile(Z);b=[x for x in n if x.endswith('.dbf')][0][:-4]
r=shapefile.Reader(shp=io.BytesIO(z.read(b+'.shp')),dbf=io.BytesIO(z.read(b+'.dbf')),shx=io.BytesIO(z.read(b+'.shx')),encoding='utf-8',encodingErrors='replace')
print([f[0] for f in r.fields][1:],len(r));print([list(r.record(i)) for i in(0,999)])
T=Transformer.from_crs(2039,4326,always_xy=True);B=collections.defaultdict(list)
F=[f[0] for f in r.fields[1:]]
for i,s in enumerate(r.iterShapeRecords()):
    if not s.shape.points: continue
    x0,y0,x1,y1=s.shape.bbox;d=s.record.as_dict();B[int(d.get('GUSH_NUM') or 0)].append(((x0+x1)/2,(y0+y1)/2,math.hypot(x1-x0,y1-y0),d.get('LOCALITY_I') or d.get('LOCALITY_ID'),d.get('LOCALITY_N') or d.get('LOCALITY_NAME')))
pickle.dump(dict(B),open('gush.pkl','wb'),-1);print(len(B))
