# Matches the tax file to the GovMap sales list: same unit, then same deal, then same building. Exec'd by build2.py (uses AR, HO, CEN, P, known, canon).
import gzip
GM=[r for r in json.load(gzip.open('../govmap/gmbs.json.gz')) if 34.94<r['x']<35.04 and 31.68<r['y']<31.79]
sh1=lambda d,n:(dt.date.fromisoformat(d)+dt.timedelta(n)).isoformat()
toks=lambda s:' '.join(sorted(re.sub(r'["\'״׳]','',s).replace('עליה','עלייה').replace('וו','ו').split()))
# one spelling per street: outside Alef the GovMap order (first name first) wins
OUR=collections.defaultdict(collections.Counter)
for s in SH: OUR[toks(s)][s]+=sum(SH[s].values())
GN=collections.defaultdict(collections.Counter);GEN={}
for r in GM:
    if r['st']: r['st']=re.sub(r'\s+',' ',r['st']).strip();GN[toks(r['st'])][r['st']]+=1;GEN.setdefault(r['st'],r['en'])
EXTRA={'דרך רבין יצחק':'יצחק רבין','הרב מרדכי צמח אליהו':'הרב מרדכי אליהו'}
def spell(s,h):
    s=EXTRA.get(s,s) if h!='alef' or s in('הרב מרדכי צמח אליהו',) else s
    a=canon(s,h);k=toks(a)
    if h=='alef': return OUR[k].most_common(1)[0][0] if k in OUR else a
    return GN[k].most_common(1)[0][0] if k in GN else OUR[k].most_common(1)[0][0] if k in OUR else a
def hood(k,x,y):
    if k in AR and HO.get(AR[k]): return HO[AR[k]]
    b=min(known,key=lambda q:((q[0]-x)*KX)**2+((q[1]-y)*111320)**2);return HO.get(b[2]) if math.hypot((b[0]-x)*KX,(b[1]-y)*111320)<250 else None
_hc={}
for r in GM:
    r['k']=f"{r['g']}/{r['c']}";q=(r['k'],round(r['x'],5),round(r['y'],5))
    if q not in _hc:_hc[q]=hood(r['k'],r['x'],r['y'])
    r['hood']=_hc[q];r['s']=str(r['s'] or '')if r['s'] else '';r['ad']=(spell(r['st'],r['hood']),str(r['h'])) if r['st'] and r['h'] else None
FL={'קרקע':0,'ראשונה':1,'ראשנה':1,'שניה':2,'שנייה':2,'שלישית':3,'רביעית':4,'חמישית':5,'שישית':6,'ששית':6,'שביעית':7,'שמינית':8,'תשיעית':9,'עשירית':10}
def floor(t):
    if not t: return ''
    t=re.sub('[\u200e\u200f]','',t);n=re.findall(r'(?:קומה|מרתף)\s*(-?\d+)',t)
    if n: v=[int(x) for x in n]
    else:
        t=t.replace('עליית גג','').replace('קרקע עליונה','קרקע')
        m=re.fullmatch(r'\s*(אחת|אחד|שתים|שתיים|שלוש|ארבע|חמש|שש|שבע|שמונה|תשע)[ -]עשרה\s*',t)
        if m: v=[{'אחת':11,'אחד':11,'שתים':12,'שתיים':12,'שלוש':13,'ארבע':14,'חמש':15,'שש':16,'שבע':17,'שמונה':18,'תשע':19}[m[1]]]
        else:
            v=[]
            for w in re.split(r'[\s,+]+',t):
                if w=='מרתף': v.append(-1);continue
                w=w if w in FL else w[1:] if w[:1]=='ו' else w
                if w in FL: v.append(FL[w])
                elif w: return ''
    v=sorted(set(v));return ''if not v or v[-1]>40 else ','.join('Basement' if x<0 else 'Ground' if x==0 else str(x) for x in dict.fromkeys(max(x,-1) for x in v))
GU=collections.defaultdict(list);GL=collections.defaultdict(list);GD=collections.defaultdict(list)
for r in GM: GU[(r['k'],r['s'])].append(r);GL[r['k']].append(r);GD[r['d']].append(r)
LK=collections.Counter()
def link(t):
    """adds t: k,sub (current lot), ad, floor, xy"""
    k,s=t['k'],t['sub'];q=f(t['portion']) or 1;full=f(t['deal_amount'])/q;m=f(t['asset_area']);t['ad']=t['xy']=None;t['fl']='';t['via']=''
    U0=GU.get((k,s),[]) if s else [];day=[r for r in U0 if r['d']==t['d']]
    if day: g=day;via='unit'
    else:
        g=[r for n in(0,-1,1) for r in GD.get(sh1(t['d'],n),[]) if abs(r['p']-full)<max(3,full*.002) and (not m or not r['m'] or abs(r['m']-m)<=1.5)];via='deal'
        same=[r for r in g if r['k']==k];g=same or g
        if len({(r['k']) for r in g})>1 or not g: g=U0;via='unit2'
    if not g and k in GL: g=GL[k];via='lot'
    if not g: LK['none']+=1;return
    ad={r['ad'] for r in g if r['ad']};one=len({r['k'] for r in g})==1
    if len(ad)==1 and one: t['ad']=next(iter(ad));t['adlot']=via=='lot'
    pts={(round(r['x'],4),round(r['y'],4)) for r in g}
    if len(pts)<=2: t['xy']=(g[0]['x'],g[0]['y'])
    if via in('unit','deal') and len({r['f'] for r in g})==1 or via=='unit2': t['fl']=floor(g[0]['f'])
    t['ghood']=g[0]['hood'] if t['xy'] else None;t['via']=via;LK[via]+=1
    # a sale under an old lot number moves to today's lot and unit
    if via=='deal' and one and g[0]['k']!=k and k not in AR:
        t['k']=g[0]['k'];t['sub']=g[0]['s'] if len({r['s'] for r in g})==1 else '';LK['old lot renumbered']+=1
def extras(T):
    """GovMap sales with no counterpart in the tax file"""
    TU={(t['gush']+'/'+t['chelka'],t['sub_chelka'].lstrip('0'),t['d']) for t in T};TD=collections.defaultdict(list);TP=collections.defaultdict(list)
    for t in T: TD[t['d']].append(t);TP[(t['gush']+'/'+t['chelka'],t['sub_chelka'].lstrip('0'))].append(t)
    GK={(r['k'],r['s'],r['d']) for r in GM};left={id(t) for t in T if (t['gush']+'/'+t['chelka'],t['sub_chelka'].lstrip('0'),t['d']) not in GK}
    out=[]
    for r in GM:
        if r['set'] not in('בית שמש',None) or not r['hood'] and r['set'] is None or (r['k'],r['s'],r['d']) in TU: continue
        near=[t for n in(-1,0,1) for t in TD.get(sh1(r['d'],n),[])]
        m=[t for t in near if abs(f(t['deal_amount'])/(f(t['portion']) or 1)-r['p'])<max(3,r['p']*.002) or abs(f(t['deal_amount'])-r['p'])<3]
        z=[t for t in m if id(t) in left];z=[t for t in z if t['gush']+'/'+t['chelka']==r['k']] or z
        if z: left.discard(id(z[0]));continue
        # every matching tax record belongs to another apartment: a separate sale when it is the same new building and size, sold at one price
        if m and not(r['s'] and r['m'] and not any(t['gush']+'/'+t['chelka']==r['k'] and t['sub_chelka'].lstrip('0')==r['s'] for t in m)): continue
        if not m and any(t['gush']==str(r['g']) and abs(f(t['asset_area'])-(r['m'] or 0))<=1 and f(t['asset_area'])>30 and f(t['room_num'])==(r['r'] or 0) for t in TD.get(r['d'],[])): LK['skipped, same home and day but other price']+=1;continue
        if any(abs(f(t['deal_amount'])-r['p'])<2 and abs((dt.date.fromisoformat(t['d'])-dt.date.fromisoformat(r['d'])).days)<200 for t in TP.get((r['k'],r['s']),[])): continue
        n=r['dn'] or r['t'] or ''
        if n in('','דירה') and (r['r'] or 0)>0 and 25<=(r['m'] or 0)<=300: n='דירה בבית קומות'
        out.append({'k':r['k'],'sub':r['s'],'d':r['d'],'deal_amount':r['p'],'deal_nature':n,'portion':1,'year_built':0,'asset_area':r['m'] or 0,'room_num':r['r'] or 0,'gm':1,'ad':r['ad'],'xy':(r['x'],r['y']),'ghood':r['hood'],'fl':floor(r['f']),'via':'gm','adlot':False})
    return out
