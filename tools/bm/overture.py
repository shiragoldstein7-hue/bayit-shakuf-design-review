import sys,os,time,pyarrow.fs as fs,pyarrow.dataset as ds,pyarrow.compute as pc,pyarrow.parquet as pq,urllib.parse as u
REL='overturemaps-us-west-2/release/2026-12-16.0/';th,ty,cols=sys.argv[1],sys.argv[2],sys.argv[3].split(',')
kw={}
p=os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
if p: kw['proxy_options']=p
try: s=fs.S3FileSystem(anonymous=True,region='us-west-2',tls_ca_file_path=os.environ.get('SSL_CERT_FILE','/etc/ssl/certs/ca-certificates.crt'),**kw)
except TypeError: s=fs.S3FileSystem(anonymous=True,region='us-west-2',**kw)
t=time.time();d=ds.dataset(REL+f'theme={th}/type={ty}/',filesystem=s,format='parquet')
print(len(d.files),'files',round(time.time()-t),flush=True)
if cols==['?']: print(d.schema);sys.exit()
b=lambda k:pc.field('bbox',k)
f=(b('xmin')<35.95)&(b('xmax')>34.2)&(b('ymin')<33.4)&(b('ymax')>29.4)
T=d.to_table(columns=cols,filter=f);print(T.num_rows,round(time.time()-t));pq.write_table(T,ty+'.parquet')
