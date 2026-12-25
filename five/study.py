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
pred=[]
for a in pd.date_range('2024-07','2026-10',freq='MS'):
 tr=ok&(t>=a-pd.DateOffset(months=12))&(t+step<a)&(y!=0)
 test=ok&(t>=a)&(t<a+pd.DateOffset(months=1))
 assert max(t[tr])+step<min(t[test])
 out=pd.DataFrame({'change':y[test]})
 if a.year>=2025:out['固定']=base.predict_proba(f[test])[:,1]
 for name,model,X in [('月次',lr(),f),('複数足',lr(),x),('決定木',HistGradientBoostingClassifier(max_iter=40,max_leaf_nodes=7,min_samples_leaf=150,learning_rate=.06,l2_regularization=10,early_stopping=False,random_state=23),x)]:
  out[name]=model.fit(X[tr],y[tr]>0).predict_proba(X[test])[:,1]
 out['平均']=(out['複数足']+out['決定木'])/2
 pred.append(out)
d=pd.concat(pred)
d.to_csv(R/'pred.csv.gz')
