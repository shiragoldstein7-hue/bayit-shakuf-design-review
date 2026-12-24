# Packs the results into il/*.json and places.json
import pickle,json,os,glob,shutil,collections,statistics as st
from build import *
RES,SEN,NM,EG=pickle.load(open(HERE+'/res.pkl','rb'));shutil.rmtree(OUT,ignore_errors=True);os.makedirs(OUT+'/il')
def heb(sid): return re.sub(r'\s+',' ',NM[sid].most_common(1)[0][0].replace('""','"').replace(' -','-')).strip()
cities=[];small=[];size=0;nf=0;MAXR=6000
def write(name,items):
    global size,nf
    p=f'{OUT}/il/{name}.json';json.dump(pack(items),open(p,'w'),ensure_ascii=False,separators=(',',':'));size+=os.path.getsize(p);nf+=1
for sid,res in sorted(RES.items(),key=lambda kv:-sum(h['n'] for h in kv[1])):
    n=sum(h['n'] for h in res)
    if n<30 or sid not in NM: continue
    he=heb(sid);nm=NM[sid].most_common(1)[0][0];e=CITY.get(sid) or town(fix(EG.get((sid,nm)) or next((v for (a,b),v in EG.items() if a==sid),None) or en(he)).replace('QAZIR','Katzir').replace('Ganne ','Ganei ').replace('Zur ','Tzur ').replace('Ziyyon','Zion'))
    hoods=[];items=[]
    for i,h in enumerate(sorted(res,key=lambda h:(h['h']=='-',-h['n']))):
        w=1 if h['h']=='*' else 2 if h['h']=='-' else 0
        if w==2 and h['n']<5: continue
        H=[str(i+1),e if w==1 else 'Other parts of '+e if w==2 else en(h['h']),he if w==1 else 'חלקים אחרים של '+he if w==2 else hk(h['h']).split(' - תכנון בעתיד')[0],h['n'],'',h['m4']]+([w] if w else [])
        hoods.append(H);items.append({**h,'SE':SEN[sid],'key':f'{sid}/{i+1}','H':H})
    dup=collections.Counter(H[1] for H in hoods)
    for H in hoods:
        if dup[H[1]]>1 and H[2]: H[1]+=f' ({H[2]})'
    if n<2500: small.append((sid,n,items))
    else:
        bins=[];
        for it in items:
            b=next((b for b in bins if b[0]+it['n']<=MAXR),None)
            if not b: b=[0,[]];bins.append(b)
            b[0]+=it['n'];b[1].append(it)
        for j,(c,v) in enumerate(bins):
            f_=f'{sid}-{j+1}'
            for it in v: it['H'][4]=f_
            write(f_,v)
    cities.append([str(sid),e,he,sum(H[3] for H in hoods),hoods])
b=[0,[]];k=1
for sid,n,items in small:
    if b[0]+n>MAXR and b[1]: write(f's{k}',b[1]);k+=1;b=[0,[]]
    for it in items: it['H'][4]=f's{k}'
    b[0]+=n;b[1]+=items
if b[1]: write(f's{k}',b[1])
bs=[];SITE=os.environ.get('SITE',os.path.dirname(os.path.abspath(__file__))+'/../../site')
for p in sorted(glob.glob(SITE+'/sales-*.json')):
    R=json.load(open(p))['rows'];v=[r[6] for r in R if r[7] in(1,3) and r[4]==4 and r[0]>=20250101];h=os.path.basename(p)[6:-5];bs.append([h,'','',sum(r[0]>=20150101 for r in R),'',int(st.median(v)) if len(v)>=8 and h!='other' else 0])
cities.append(['beit-shemesh','Beit Shemesh','בית שמש',sum(x[3] for x in bs),bs]);cities.sort(key=lambda c:-c[3])
DI=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/dist.json'))  # district (1-6) from tools/rents/build.py, for the rent averages
for c in cities: c.append(DI.get(c[0],0))
json.dump({'_about':'Every town in the site. For each: id, English name, Hebrew name, number of sales, and its neighborhoods (id, English, Hebrew, sales, file under il/, typical 4-room second-hand price since January 2025 or 0, 1 = the whole town / 2 = sales with no known neighborhood). Sources: GovMap sales list and the Israel Tax Authority list, both from the open archive over.org.il.','cities':cities},open(OUT+'/places.json','w'),ensure_ascii=False,separators=(',',':'))
print('towns',len(cities),'neighborhoods',sum(len(c[4]) for c in cities),'sales',sum(c[3] for c in cities),'files',nf,'MB',round(size/1e6,1),'largest KB',max(os.path.getsize(p) for p in glob.glob(OUT+'/il/*'))//1000,'places KB',os.path.getsize(OUT+'/places.json')//1000)
if __name__=='__main__':
    for c in cities[:9]: print(c[1],c[3],[(h[1],h[3],h[5]) for h in c[4][:6]])
    dn=collections.Counter(c[1] for c in cities);print('same English name',[k for k,v in dn.items() if v>1][:30]);print([c[1] for c in cities[60:220]])
