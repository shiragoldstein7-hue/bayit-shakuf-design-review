"""Rent averages for the site, from two official files:
 a4_9_e.xlsx  Central Bureau of Statistics, table 4.9 (rents by district and big city)
 loc.json     data.gov.il list of localities (which district a town is in)
Writes rents.js text to stdout and the district of each town to dist.json."""
import openpyxl,json,sys
xl,loc,places=sys.argv[1:4]
D={'1':'Jerusalem','2':'North','3':'Haifa','4':'center','5':'Tel Aviv','6':'South'}
K={'1-2':'1-2','2.5-3':'2.5-3','3.5-4':'3.5-4','4.5 +':'4.5+'}
out={};cur=None
for r in openpyxl.load_workbook(xl,data_only=True).worksheets[0].iter_rows(min_row=6,values_only=True):
    n=str(r[0] or '').strip()
    if n.startswith('('): break
    if n=='Total': cur='il'
    elif 'District -' in n: cur='d'+n.split('-')[-1].strip()
    elif n not in K and '-' in n: cur=n.split('-')[-1].strip();cur='beit-shemesh' if cur=='2610' else cur
    if not cur or not isinstance(r[17],(int,float)): continue
    k=K.get(n,'all')
    # latest quarter, its sampling error, and the same quarter a year earlier. 4.5+ was redefined in 2026, so it has no earlier figure
    out.setdefault(cur,{})[k]=[round(r[17]),round(r[18])]+([round(r[7])] if k not in('4.5+','all') else [])
S={str(x['סמל_ישוב']).strip():str(x['סמל_נפה']).strip()[0] for x in json.load(open(loc))['result']['records']}
S.update({'1707':'2','3701':'2','1728':'2','1722':'2','1724':'2','1745':'4','beit-shemesh':'1'})
P=json.load(open(places))
json.dump({c[0]:int(S[c[0]]) for c in P['cities'] if S.get(c[0],'7') in D},open(sys.argv[4],'w'))
print('const RENTS='+json.dumps(out,separators=(',',':'))+';')
