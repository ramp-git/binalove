import pandas as pd,numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import joblib
from pathlib import Path
R=Path(__file__).parent
summary=[];month=[];hours=[];logs=[]
def report(n,label,phase,market,t,p,side):
 if not len(p):return
 eq=p.cumsum();peak=np.maximum.accumulate(np.r_[0,eq])[1:]
 draw=peak-eq;dd=draw/np.maximum(1,100000+peak)
 i=np.arange(len(p));streak=i-np.maximum.accumulate(np.where(p>=0,i,-1))
 stop=np.flatnonzero((streak>=8)|(dd>=.1))
 k=stop[0]+1 if len(stop) else len(p)
 note=('下落率' if dd[k-1]>=.1 else '連敗') if len(stop) else '完了'
 head=[phase,market,n,label]
 summary.append(head+[len(p),sum(p>0),sum(p<0),sum(p==0),round(eq[-1]),round(p.mean(),3),round(draw.max()),k,round(eq[k-1]),round(dd[:k].max()*100,2),note,str(t[k-1])])
 logs.append(pd.DataFrame(dict(phase=phase,market=market,minutes=n,model=label,entry=t[:k],direction=side[:k],profit=p[:k],balance=100000+eq[:k])))
 if phase=='2026':
  for group,result in [(t.month,month),(t.hour,hours)]:
   for u in np.unique(group):
    q=p[group==u];result.append(head+[u,len(q),sum(q>0),sum(q<0),round(q.sum())])
for n in [1,5,15]:
 a=pd.read_csv(R/f'M{n}.csv.gz',index_col=0,parse_dates=True)
 c=a.close;t=a.index
 # features end at t-1, enter t, close t+1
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
 train=ok&(t+step<'2025-01-01')&(y!=0)
 model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=200)).fit(f[train],y[train]>0)
 joblib.dump(model,R/f'm{n}.joblib')
 good=ok&(t>='2025-01-01')
 f=f[good];y=y[good].to_numpy();t=f.index
 prob=model.predict_proba(f)[:,1]
 signals={'方向予測':np.where(prob>.55,1,np.where(prob<.45,-1,0)),
 'RSI逆張り':np.where((f.rsi<.3)&(f.z<-2),1,np.where((f.rsi>.7)&(f.z>2),-1,0)),
 'MACD順張り':np.where((f.mac>0)&(f['hist']>0)&(f.mid>0)&(f.slow>0),1,np.where((f.mac<0)&(f['hist']<0)&(f.mid<0)&(f.slow<0),-1,0))}
 for phase,start,end in [('2025','2025-01-01','2026-01-01'),('2026','2026-01-01','2026-11-01'),('11月参考','2026-11-01','2026-12-01')]:
  for label,s in signals.items():
   use=(t>=start)&(t+step<end)&(s!=0)
   d=y[use]*s[use]
   for market,p in [('FX 2銭',d-20),('FX 0.2銭',d-2),('バイナリー',np.where(d>0,800,np.where(d<0,-1000,0)))]:
    report(n,label,phase,market,t[use],p,s[use])
head='期間 商品 分足 戦略'.split()
df=pd.DataFrame(summary,columns=head+' 全件 勝 負 同値等 全損益 平均損益 最大下落円 停止適用件数 停止適用損益 停止適用最大下落率 終了理由 最終開始JST'.split())
for name,table in [('summary',df),('monthly',pd.DataFrame(month,columns=head+' 月 件数 勝 負 損益'.split())),('hourly',pd.DataFrame(hours,columns=head+' 時 件数 勝 負 損益'.split())),('orders',pd.concat(logs))]:
 table.to_csv(R/(name+'.csv'),index=False,encoding='utf-8-sig')
print(df[(df.期間=='2026')&(df.戦略=='方向予測')].to_string(index=False))
for m,g in df[df.期間=='2025'].groupby('商品'):
 g=g[g.全件>=100].copy();g['score']=g.全損益-g.最大下落円*.5
 print(m,g.nlargest(1,'score')[['分足','戦略','score']].values)
print(df[(df.期間=='2026')&(df.全損益>0)].iloc[:,:9])
