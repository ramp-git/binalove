from pathlib import Path
import pandas as pd,numpy as np
R=Path(__file__).parent
d=pd.read_csv(R/'predictions.csv.gz',index_col=0,parse_dates=True)
dates=pd.period_range('2025-01','2026-10',freq='M').astype(str)
summary=[];logs=[];monthly=[];groups=[]
for model in ['月次','週次']:
 a=d[(d[model]>.55)|(d[model]<.45)].copy()
 a['score']=np.maximum(a[model],1-a[model])
 a['side']=np.sign(a[model]-.5)
 a['p']=np.select([a.change*a.side>0,a.change*a.side<0],[400,-500],0)
 a['month']=a.index.strftime('%Y-%m')
 a['session']=a.index.hour//6
 a['trend']=np.select([a.er>=.35,a.er<.2],['トレンド','レンジ'],'中間')
 a['band']=np.select([a.score>.60,a.score>.575],['60超','57.5超〜60'],'55超〜57.5')
 for key in ['session','trend','band','shock']:
  for (year,g),h in a.groupby([a.index.year,key]):
   groups.append([model,year,key,g,len(h),round((h.p>0).mean()*100,2),h.p.sum()])
 rules={'基準':a.score>0,'急変回避':~a.shock,'トレンド限定':a.er>=.35,'レンジ限定':a.er<.2,'57.5%超':a.score>.575,'60%超':a.score>.60,'3敗後24h休止':a.score>0,'時間帯選別':a.score>0}
 # exclude 6-hour blocks with negative trailing 6-month results at 20+ observations
 for m in dates:
  start=pd.Timestamp(m)
  h=a[(a.index>=start-pd.DateOffset(months=6))&(a.index+pd.Timedelta(minutes=5)<start)]
  bad=[k for k,q in h.groupby('session') if len(q)>=20 and q.p.sum()<0]
  rules['時間帯選別'].loc[(a.month==m)&a.session.isin(bad)]=False
 for name,mask in rules.items():
  key=model+'・'+name
  b=a[mask]
  cash=peak=100000;dd=loss=0;end='完了';until=pd.Timestamp.min;done=[]
  for t,q in b.iterrows():
   if t<until:continue
   cash+=q.p;peak=max(peak,cash);dd=max(dd,100*(peak-cash)/peak)
   loss=loss+1 if q.p<0 else 0
   done.append(t);logs.append([key,t,q.side,q.score,q.p,cash,dd])
   if loss>=8 or dd>=10:
    end='連敗' if loss>=8 else '下落率';break
   if loss and loss%3==0 and name=='3敗後24h休止':until=t+pd.Timedelta(minutes=5,hours=24)
  h=b.loc[done]
  v=h.groupby('month').p.sum().reindex(dates,fill_value=0)
  monthly.append([key,*v])
  rate=lambda x: round(100*(x.p>0).mean(),2) if len(x) else None
  y=h[h.index.year==2025];z=h[h.index.year==2026]
  half=min(v.iloc[:6].sum(),v.iloc[6:12].sum())
  summary.append([key,len(h),rate(h),cash-100000,round(dd,2),sum(v>0),sum(v<0),v.sum()-v.max(),len(y),rate(y),y.p.sum(),len(z),rate(z),z.p.sum(),end,half if len(y)>=60 and half>0 else 0])
def save(name,rows,cols):
 x=pd.DataFrame(rows,columns=cols);x.to_csv(R/(name+'.csv'),index=False,encoding='utf-8-sig');return x
s=save('summary',summary,'方式 件数 勝率 損益 最大下落率 黒字月 赤字月 最良月除外 25件 25率 25損益 26件 26率 26損益 状況 選定点'.split())
v=save('monthly',monthly,['方式',*dates])
save('groups',groups,'再学習 年 区分 条件 件数 勝率 損益'.split())
save('trades',logs,'方式 開始JST 方向 スコア 損益 残高 最大下落率'.split())
assert summary[0][1:4]==[462,58.66,14400]
print(s.iloc[:,[0,1,2,3,4,7,10,13,15]].to_string(index=False))
