# Plots where one address may hold two buildings: the tax records list two building years at least 5 years apart (3 or more homes each, sold when new), and every sale on the plot has the same address.
# Writes site/twins.json: {"block-parcel": [older year, newer year]}. Run last, on site/. TAX = folder with the tax files.
import csv,json,glob,os,collections
H=os.path.dirname(os.path.abspath(__file__));S=H+'/../../site';TAX=os.environ.get('TAX',H+'/../tax')
A=collections.defaultdict(set);N=collections.Counter()
def add(r,st):
    k=r[8].rsplit('-',1)[0];N[k]+=1
    if r[1]>=0 and r[2]: A[k].add((st[r[1]],str(r[2])))
for p in glob.glob(S+'/sales-*.json'):
    d=json.load(open(p));[add(r,d['st']) for r in d['rows']]
for p in glob.glob(S+'/il/*.json'):
    d=json.load(open(p))
    for h in d['h'].values(): [add(r,d['st']) for r in h['rows']]
Y=collections.defaultdict(lambda:collections.defaultdict(set))
for p in glob.glob(TAX+'/*.csv'):
    for r in csv.DictReader(open(p,encoding='utf-8-sig')):
        k=r['gush']+'-'+r['chelka']
        if len(A.get(k,()))!=1 or N[k]<10: continue
        y=int(float(r['year_built'] or 0))
        if 1900<y<2035 and float(r['asset_area'] or 0)>=30: Y[k][y].add((r['deal_date'],r['sub_chelka'],r['deal_amount']))
o={}
for k,v in Y.items():
    # homes sold new: from 5 years before the building year to 1 year after. A wrong or rounded year in the records has no such sales around it
    w={y:{x for x in b if y-5<=int(x[0][6:])<=y+1} for y,b in v.items()};y=sorted(a for a in w if len({x[1:] for x in w[a]})>=3 and len(w[a])>=.25*len(v[a]))
    first=lambda a:min(x[0][6:]+x[0][3:5] for x in w[a])
    z=[(a,b) for a in y for b in y if b-a>=5 and b>=2014 and first(b)>first(a)]
    if z: o[k]=max(z,key=lambda q:min(len(w[q[0]]),len(w[q[1]])))
json.dump(o,open(S+'/twins.json','w'),separators=(',',':'));print('plots',len(o),'of',len(Y),collections.Counter(b-a for a,b in o.values()).most_common(8),'newer since 2015:',sum(b>=2015 for a,b in o.values()),o.get('9042-58'))
