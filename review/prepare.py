import pandas as pd, numpy as np,zipfile
from pathlib import Path
parts=[]
for f in sorted(Path('attachments').rglob('HISTDATA_COM_ASCII_USDJPY_M1*.zip'),key=lambda x:x.name):
 with zipfile.ZipFile(f) as z:
  name,=[n for n in z.namelist() if n.lower().endswith('.csv')]
  a=pd.read_csv(z.open(name),sep=';',header=None,names=['t','o','h','l','c','v'])
  a.t=pd.to_datetime(a.t,format='%Y%m%d %H%M%S')
  a['source']=name.split('_')[-1][:-4]
  parts.append(a)
d=pd.concat(parts,ignore_index=True)
dup=d.t.duplicated(False)
bad=~((d.l>0)&(d.h<10000)&(d.l<=d[['o','c']].min(axis=1))&(d.h>=d[['o','c']].max(axis=1))&d[['o','c']].notna().all(axis=1))
q=d.assign(duplicate=dup,invalid=bad,ok=~(dup|bad)).groupby('source').agg({'t':['min','max','size'],'duplicate':'sum','invalid':'sum','ok':'sum'})
print(q);q.to_csv('review/audit.csv')
d=d[~(dup|bad)].set_index('t').sort_index()
print(len(d),d.c.min(),d.c.max())
for n in [1,5,15]:
 b=d.c.groupby(d.index.floor(f'{n}min')).agg(['last','size'])
 b=b[b['size']==n]['last']
 b.index+=pd.Timedelta(minutes=n,hours=14)
 b.to_csv(f'review/M{n}.csv.gz',header=['close'],index_label='datetime',date_format='%Y-%m-%d %H:%M')
 print(n,len(b))
