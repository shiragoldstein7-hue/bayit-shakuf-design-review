import json,re
exec(open('build2.py').read().split("U=collections.defaultdict(list);raw")[0])
exec(open('link.py').read())
POS=json.load(open('pos.json'));ADR=json.load(open('adr.json'));EN=json.load(open('en.json'))
def rdp(p,e):
    if len(p)<3: return p
    a,b=p[0],p[-1];dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy) or 1e-9;m=i=0
    for j in range(1,len(p)-1):
        d=abs(dy*(p[j][0]-a[0])-dx*(p[j][1]-a[1]))/L if L>1e-6 else math.hypot(p[j][0]-a[0],p[j][1]-a[1])
        if d>m:m,i=d,j
    return rdp(p[:i+1],e)[:-1]+rdp(p[i:],e) if m>e else [a,b]
def simp(r):
    q=[(p[0]*KX,p[1]*111320) for p in r];h=max(range(len(q)),key=lambda i:math.hypot(q[i][0]-q[0][0],q[i][1]-q[0][1]))
    if h==0: return None
    s=rdp(q[:h+1],1.5)[:-1]+rdp(q[h:],1.5);return [(x/KX,y/111320) for x,y in s]
osm=json.load(open('buildings_orig.json'))
for h in G:
    B={};W=collections.defaultdict(list)
    if h=='alef': B={b['a']:b for b in osm['buildings']}
    nx=far=0
    for k,(s,n) in ADR.items():
        if HO.get(AR.get(k))!=h or k not in P: continue
        a=s+' '+n;p=P[k][0]['point'];q=CEN[k][2] if k in O else (p['lon'],p['lat'])
        if a not in B and a not in POS.get(h,{}): B[a]={'a':a,'lat':round(q[1],6),'lon':round(q[0],6)};nx+=1
    for a,(x,y) in POS.get(h,{}).items():
        if hood('',x,y)!=h: far+=1;continue
        if a not in B: B[a]={'a':a,'lat':round(y,6),'lon':round(x,6)};nx+=1
    for k,(i,_) in P.items():
        if HO.get(AR[k])==h:
            for q in i['addresses']:
                if q.get('street') and q.get('lat') and ok(canon(q['street'],h),h): W[spell(q['street'],h)].append((q['lon'],q['lat']))
    if h=='alef':
        json.dump({'_about':osm['_about']+' Addresses added 24 Dec 2026 from over.org.il are placed at the point GovMap gives, or at the middle of their land lot (Survey of Israel).','buildings':list(B.values())},open('out/buildings.json','w'),ensure_ascii=False,separators=(',',':'));print(h,'added',nx,'total',len(B));continue
    pts=[(b['lon'],b['lat']) for b in B.values()];xs=sorted(p[0] for p in pts);ys=sorted(p[1] for p in pts);pad=.0022
    box=(xs[0]-pad,xs[-1]+pad,ys[0]-pad,ys[-1]+pad);b=[]
    ox,oy=round(box[0],4),round(box[2],4)
    for k,r in O.items():
        A,per,c=CEN[k]
        if not(box[0]<c[0]<box[1] and box[2]<c[1]<box[3]) or A<60 or A>25000 or 4*math.pi*A/per**2<.22: continue
        s=simp(r)
        if s and len(s)>=3: b.append([[round((x-ox)*1e5),round((y-oy)*1e5)] for x,y in s])
    ways=[]
    for s,v in W.items():
        v=sorted(set(v))
        if len(v)<2: continue
        ax=0 if (v[-1][0]-v[0][0])*KX>(max(y for _,y in v)-min(y for _,y in v))*111320 else 1
        v.sort(key=lambda p:p[ax]);m=v[len(v)//2];ways.append({'n':s,'ne':EN.get(s,s),'k':1,'p':[[round(c,6) for c in p] for p in (v[0],m,v[-1])]})
    json.dump({'_about':'Lot outlines: Survey of Israel, via the open archive over.org.il. Points are the middle of each lot.','origin':[ox,oy],'b':b,'buildings':list(B.values()),'ways':ways},open(f'out/map-{h}.json','w'),ensure_ascii=False,separators=(',',':'))
    print(h,'buildings',len(B),'lots',len(b),'off-area points dropped',far,'labels',len(ways),'KB',os.path.getsize(f'out/map-{h}.json')//1000)
# schools
from pyproj import Transformer
T=Transformer.from_crs(2039,4326,always_xy=True);SC=collections.defaultdict(list);skip=0
AP=[(q['lon'],q['lat'],canon(q['street'],HO.get(AR[k])),HO.get(AR[k])) for k,(i,_) in P.items() for q in i['addresses'] if q.get('street') and q.get('lat')]
for r in json.load(open('../hey/sch.json'))['result']['records']:
    if r['TEUR_STATUS']!='פעיל': continue
    if not r.get('X') or float(r['X'])<1000: skip+=1;continue
    lon,lat=T.transform(float(r['X']),float(r['Y']));m=min(AP,key=lambda q:((q[0]-lon)*KX)**2+((q[1]-lat)*111320)**2);d=math.hypot((m[0]-lon)*KX,(m[1]-lat)*111320)
    if d>250 or not m[3]: skip+=1;continue
    t=r['TEUR_TAT_SUG_MISGERET'];k='daycare' if t=='מעון יום' else 'kg' if t=='גן ילדים' else 'school';o={'k':k,'lat':round(lat,6),'lon':round(lon,6),'near':spell(m[2],m[3]),'near_en':EN.get(spell(m[2],m[3]),m[2]),'sub':'','stream':r['TEUR_PIKOH1'],'gender':r['TEUR_HERKEV_UCHLOSIYA'],'stage':r['TEUR_SHLAV_HINUH']}
    if k=='school': o['name']=r['SHEM_MOSAD']
    SC[m[3]].append(o)
for h,v in SC.items():
    print('schools',h,collections.Counter(o['k'] for o in v),collections.Counter(o['stream'] for o in v))
    if h!='alef': json.dump({'_about':'Active schools, kindergartens and daycares, Education Ministry list on data.gov.il, 5 Oct 2026. Kindergarten and daycare names are left out because many are a person\'s name.','items':v},open(f'out/schools-{h}.json','w'),ensure_ascii=False,separators=(',',':'))
print('schools skipped',skip)
