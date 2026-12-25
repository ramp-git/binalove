import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import pandas as pd,numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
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
x=f.copy()
for k in [1,15]:
 p=read(k)
 for lag in [1,3,10]:
  v=p.diff(lag).where(p.index.to_series().diff(lag)==pd.Timedelta(minutes=k*lag))
  x[f'm{k}_{lag}']=v.reindex((t-step).floor(f'{k}min')).to_numpy()/f.vol
x=x.fillna(0).clip(-12,12)
er=(c.diff(20).abs()/r.abs().rolling(20).sum()).shift()

def predict(bars):
    duration = step * bars
    target = ((c.shift(-bars) - c) * 1000).round()
    valid = ok & (t.to_series().shift(-bars) - t == duration)
    test = valid & (t >= '2025') & (t + duration < '2026-11')
    out = pd.DataFrame({'change':target, 'er':er}).loc[test]
    for name, freq, start, offset in [
        ('monthly','MS','2025-01-01',pd.DateOffset(months=1)),
        ('weekly','W-MON','2024-12-30',pd.Timedelta(days=7))
    ]:
        for cutoff in pd.date_range(start,'2026-10-31',freq=freq):
            train = valid & (t >= cutoff-pd.DateOffset(months=12)) & (t+duration < cutoff) & (target != 0)
            idx = out.index[(out.index >= cutoff) & (out.index < cutoff+offset)]
            if len(idx):
                assert t[train].max()+duration < idx.min()
                model = lr().fit(x[train],target[train]>0)
                out.loc[idx,name] = model.predict_proba(x.loc[idx])[:,1]
    assert not out.isna().any().any()
    return out

if __name__=='__main__':
    for bars in (1,2,3):
        predict(bars).to_csv(R/f'scores-{bars}.csv.gz')
