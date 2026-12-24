"""Join the files pack.py made into bundles of about 900 KB (the site can hold 512 files). usage: bundle.py <pack.py output folder> <site/bm>. files.json says which bundle holds which sales file."""
import os,sys,json,glob
F=sorted(glob.glob(sys.argv[1]+'/*.json'));O=sys.argv[2];os.makedirs(O,exist_ok=True);B=[];z=1e9
for f in F:
    n=os.path.getsize(f)
    if z+n>900000: B.append([]);z=0
    B[-1].append(f);z+=n
ix={}
for i,g in enumerate(B,1):
    o={}
    for f in g:
        k=os.path.basename(f)[:-5];ix[k]=i;d=json.load(open(f))
        if 'o' in d: o[k]=d
        else: o.update(d)
    json.dump(o,open(f'{O}/{i}.json','w'),separators=(',',':'))
json.dump(ix,open(f'{O}/files.json','w'),separators=(',',':'))
