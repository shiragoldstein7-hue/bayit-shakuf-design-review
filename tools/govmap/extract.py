import pyarrow.parquet as q,pyarrow.compute as pc,pyarrow as pa,csv,json,struct,collections
T=list(csv.DictReader(open('../nat/bs.csv',encoding='utf-8-sig')));GU={int(r['gush']) for r in T}
f=q.ParquetFile('gm.parquet');out=[]
for i in range(f.num_row_groups):
    t=f.read_row_group(i);m=pc.or_(pc.fill_null(pc.equal(t['settlementNameHeb'],'בית שמש'),False),pc.is_in(t['gushNum'],pa.array(sorted(GU),t.schema.field('gushNum').type)));out+=t.filter(m).to_pylist()
print('rows',len(out),collections.Counter(r['settlementNameHeb'] for r in out).most_common(6))
print({k:sum(r[k] not in(None,'',0) for r in out) for k in out[0]});print(collections.Counter(r['neighborhood'] for r in out).most_common(45))
def geo(b):
    # GeoPackage/EWKB/WKB point
    o=b.find(b'\x01\x01\x00\x00\x00');return struct.unpack('<dd',b[o+5:o+21]) if o>=0 else (b[:30].hex(),0)
R=[]
for r in out:
    x,y=geo(r['geometry']);R.append({'g':r['gushNum'],'c':r['parcelNum'],'s':r['subParcelNum'],'d':r['dealDate'].isoformat()[:10] if r['dealDate'] else '','p':r['dealAmount'],'st':r['streetNameHeb'],'en':r['streetNameEng'],'h':r['houseNum'],'f':r['floorNo'],'m':r['assetArea'],'r':r['assetRoomNum'],'n':r['neighborhood'],'t':r['propertyTypeDescription'],'dn':r['dealNatureDescription'],'x':x,'y':y,'set':r['settlementNameHeb'],'id':r['dealId']})
json.dump(R,open('gmbs.json','w'),ensure_ascii=False);print(R[0],R[-1])
K=collections.defaultdict(list)
for r in R:K[(r['g'],r['c'],r['s'] or 0,r['d'])].append(r)
hit=price=addr=0;lots={(r['g'],r['c']) for r in R};nl=0;un=collections.defaultdict(list)
for t in T:
    k=(int(t['gush']),int(t['chelka']),int(t['sub_chelka'] or 0),t['deal_date'][6:]+'-'+t['deal_date'][3:5]+'-'+t['deal_date'][:2]);v=K.get(k)
    nl+=(k[0],k[1]) in lots
    if v: hit+=1;addr+=bool(v[0]['st']);price+=any(abs((a['p'] or 0)-float(t['deal_amount'] or 0))<2 for a in v)
print('tax',len(T),'same unit+day',hit,'price same',price,'addr',addr,'lot known',nl)
print('gm by year',sorted(collections.Counter(r['d'][:4] for r in R).items()))
