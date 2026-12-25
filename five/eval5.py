import pandas as pd,numpy as np
from pathlib import Path
R=Path(__file__).parent
d=pd.read_csv(R/'pred.csv.gz',index_col=0,parse_dates=True)
t=d.index
periods=pd.date_range('2025-01','2026-10',freq='MS')
sig={s:np.where(d[s]>.55,1,np.where(d[s]<.45,-1,0)) for s in d if s!='change'}
def profit(v,m):return np.where(v>0,800,np.where(v<0,-1000,0)) if m=='BO' else v-int(m)
def stats(p):
 if not len(p):return [0,0,0,None,0,None,0,0,None,0,0,'なし']
 eq=np.cumsum(p);peak=np.maximum.accumulate(np.r_[0,eq])[1:];dd=peak-eq
 i=np.arange(len(p));streak=i-np.maximum.accumulate(np.where(p>=0,i,-1))
 stop=np.flatnonzero((streak>=8)|(dd>=.1*(100000+peak)))
 k=stop[0]+1 if len(stop) else len(p)
 return [len(p),sum(p>0),sum(p==0),round(100*np.mean(p>0),2),int(eq[-1]),round(p.mean(),2),int(dd.max()),k,round(np.mean(p[:k]>0)*100,2),int(eq[k-1]),round(max(100*dd[:k]/(100000+peak[:k])),2),'完了' if not len(stop) else '連敗' if streak[k-1]>=8 else '下落率']
results=[];monthly=[];decisions=[];logs=[]
for m,title in [('BO','バイナリー'),('20','FX 2銭'),('2','FX 0.2銭')]:
 auto=np.zeros(len(t),int)
 for a in periods:
  hist=(t>=a-pd.DateOffset(months=6))&(t+pd.Timedelta(minutes=5)<a)
  nextm=(t>=a)&(t<a+pd.DateOffset(months=1))
  top=0;pick='見送り'
  for name in ['月次','複数足','決定木','平均']:
   s=sig[name];q=hist&(s!=0)
   v=stats(profit(d.change.values[q]*s[q],m))
   score=v[4]-.5*v[6]
   if v[0]>=50 and score>top:top=score;pick=name
  if pick!='見送り':auto[nextm]=sig[pick][nextm]
  decisions.append([title,a.strftime('%Y-%m'),pick,top])
 for name,s in {**sig,'自動選択':auto}.items():
  sel=(s!=0)&(t>='2025')
  p=profit(d.change.values[sel]*s[sel],m);ts=t[sel]
  logs.append(pd.DataFrame(dict(market=title,model=name,entry=ts,side=s[sel],pnl=p)))
  for period,mask in [('2025',ts.year==2025),('2026',ts.year==2026),('通算',ts.year>0)]:
   results.append([title,name,period]+stats(p[mask]))
  for a in periods:
   monthly.append([title,name,a.strftime('%Y-%m')]+stats(p[(ts>=a)&(ts<a+pd.DateOffset(months=1))])[:7])
cols='商品 方式 期間 件数 勝 ゼロ 勝率 損益 平均 最大下落額 停止適用件数 停止適用勝率 停止適用損益 停止適用最大下落率 状況'.split()
df=pd.DataFrame(results,columns=cols)
for n,z in [('results',df),('months',pd.DataFrame(monthly,columns=cols[:10])),('selection',pd.DataFrame(decisions,columns=['商品','月','採用','スコア'])),('signals',pd.concat(logs))]:
 z.to_csv(R/(n+'.csv'),index=False,encoding='utf-8-sig')
print(df[df.期間=='通算'].iloc[:,[0,1,3,6,7,8,10,12]].to_string(index=False))
