import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import pandas as pd,numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import HistGradientBoostingClassifier
from pathlib import Path
R=Path(__file__).parent
def read(n):return pd.read_csv(R/f'M{n}.csv.gz',index_col=0,parse_dates=True).close
c=read(5);t=c.index;n=5
r=c.diff();vol=r.abs().rolling(20).mean().clip(lower=.001)
rsi=r.clip(lower=0).rolling(14).sum()/r.abs().rolling(14).sum()
z=(c-c.rolling(20).mean())/c.rolling(20).std()
mac=c.ewm(span=12,adjust=False).mean()-c.ewm(span=26,adjust=False).mean()
hist=mac-mac.ewm(span=9,adjust=False).mean()
f=pd.DataFrame(dict(rsi=rsi,z=z,mac=mac/vol,hist=hist/vol,vol=vol,fast=r/vol,slow=c.diff(15)/vol,mid=c.diff(5)/vol)).shift().clip(-12,12)
f['sin']=np.sin(t.hour*np.pi/12);f['cos']=np.cos(t.hour*np.pi/12)
step=pd.Timedelta(minutes=n)
ok=(t.to_series().diff(41)==41*step)&(t.to_series().shift(-1)-t==step)&f.notna().all(axis=1)
y=((c.shift(-1)-c)*1000).round()
def lr():return make_pipeline(StandardScaler(),LogisticRegression(max_iter=200))
train=ok&(t+step<'2025-01-01')&(y!=0)
base=lr().fit(f[train],y[train]>0)
x=f.copy()
for k in [1,15]:
 p=read(k)
 for lag in [1,3,10]:
  v=p.diff(lag).where(p.index.to_series().diff(lag)==pd.Timedelta(minutes=k*lag))
  x[f'm{k}_{lag}']=v.reindex((t-step).floor(f'{k}min')).to_numpy()/f.vol
x=x.fillna(0).clip(-12,12)
er=(c.diff(20).abs()/r.abs().rolling(20).sum()).shift()
shock=(r.abs().shift()>3*vol.shift(2))
out=pd.DataFrame({'change':y,'er':er,'shock':shock},index=t).loc[ok&(t>='2025')&(t<'2026-11')]
for name,freq,start,offset in [('月次','MS','2025-01-01',pd.DateOffset(months=1)),('週次','W-MON','2024-12-30',pd.Timedelta(days=7))]:
 for a in pd.date_range(start,'2026-10-31',freq=freq):
  tr=ok&(t>=a-pd.DateOffset(months=12))&(t+step<a)&(y!=0)
  idx=out.index[(out.index>=a)&(out.index<a+offset)]
  if len(idx):
   assert t[tr].max()+step<idx.min()
   out.loc[idx,name]=lr().fit(x[tr],y[tr]>0).predict_proba(x.loc[idx])[:,1]
assert not out.isna().any().any()
out.to_csv(R/'predictions.csv.gz')
