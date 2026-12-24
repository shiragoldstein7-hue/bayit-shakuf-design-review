import json,os,collections,csv
O={}
for fn in sorted(os.listdir('own')):
    for x in json.load(open('own/'+fn))['features']: O[x['id']]=x
print(len(O));x=next(iter(O.values()));print(x['properties'],x['geometry']['type'])
g=collections.Counter(k.split('/')[0] for k in O)
c=collections.Counter()
for r in csv.DictReader(open('../nat/bs.csv',encoding='utf-8-sig')):
    c[r['gush'],r['gush']+'/'+r['chelka'] in O]+=1
for k in ('34281','34579','34580','5208','5239','5240','5231','34295','34578','5220','5210','5230','34296','34297','34515','34575'): print(k,'lots',g[k],'sales located',c[k,True],'not',c[k,False])
print('all',sum(n for k,n in c.items() if k[1]),sum(n for k,n in c.items() if not k[1]))
