import history as h,collections,csv,json
from playwright.sync_api import sync_playwright
src=next(h.ROOT.glob('attachments/*/HISTDATA_COM_ASCII_USDJPY_M1202611.zip'))
a=list(h.hist_rows(src.read_bytes(),'USDJPY'))
count=collections.Counter(t for t,b in a)
d={t+h.dt.timedelta(hours=9,minutes=1):b for t,b in a if count[t]==1}
assert len(d)==14356
t0=sorted(d)[int(.7*len(d))]
while t0.minute%15:t0+=h.MIN
print(t0,min(d),max(d))
series={}
for n in [1,5,15]:
 rows=[]
 for t in sorted(d):
  if t.minute%n:continue
  bars=[d.get(t-h.MIN*i) for i in reversed(range(n))]
  if None in bars:continue
  rows.append([t.strftime('%Y-%m-%d %H:%M'),bars[0][0],max(b[1] for b in bars),min(b[2] for b in bars),bars[-1][3]])
 with open(f'USDJPY-{n}m.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(['datetime','open','high','low','close']);w.writerows(rows)
 series[n]=''.join(f'{r[0]},{r[-1]}\n' for r in rows)
 print(n,len(rows))
page=h.Path('trade.html').read_text()
page=page.replace('cut=Math.floor(data.length*.7)','cut=typeof uploaded!=="undefined"&&data.at(-1)[0].length===16&&data[0][0].startsWith("2026-11")&&data[0][0]<"CUT"&&data.at(-1)[0]>"CUT"?data.findIndex(r=>r[0]>="CUT"):Math.floor(data.length*.7)'.replace('CUT',t0.strftime('%Y-%m-%d %H:%M')))
page=page.replace('</header>','''</header><section><h2>HistData ｜ USD/JPY 2026年11月前半</h2>
<p>添付データに切り替え　<button onclick="month(1)">1分足</button> <button onclick="month(5)">5分足</button> <button onclick="month(15)">15分足</button></p>
<p>時刻は日本時間の足終了時刻。価格が重複した4時刻の8行と不完全な集約足を除外。検証開始はCUT。方向予測と期待損益は逐次学習します。短期間の参考結果です。</p></section>'''.replace('CUT',str(t0)))
page=page.replace('// MINUTE_DATA','var uploaded='+json.dumps(series)+"""
function month(n){
 $('pair').value='USD';currentPair='USD';$('symbol').textContent='USD / JPY'
 loadData(uploaded[n],'HistData BID '+n+'分足 JST')
}
$('method').selectedIndex=2
month(1)
""")
h.Path('USDJPY-Nov.html').write_text(page)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 tab=b.new_page();tab.on('pageerror',lambda e:print(e));tab.set_content(page)
 with open('results.csv','w',encoding='utf-8-sig',newline='') as f,open('transactions.csv','w',encoding='utf-8-sig',newline='') as g:
  w=csv.writer(f);v=csv.writer(g)
  w.writerow('分足 商品 方式 取引数 勝率 純損益円 最大下落率 最終日時 終了理由 間隔超過件数'.split())
  v.writerow('分足 商品 方式 開始 方向 開始値 終了 終値 損益 残高 戦略 理由'.split())
  for n in series:
   for i,m in enumerate(['FX','バイナリー']):
    out=tab.evaluate("""([n,i])=>{$('mode').selectedIndex=i;month(n);return [j=>folds.find(f=>j<f.end).k,7,8].map((k,j)=>{
 if(!j){let plans=folds.map(f=>({...select(f.start,false),end:f.end})); k=x=>plans.find(f=>x<f.end).k}
 let e=engine(cut,data.length,k);while(e.step()){}
 let {balance,dd,reason,i:end}=e.result,L=e.log
 return [L.length,L.length?(100*L.filter(r=>r[5]>0).length/L.length).toFixed(1)+'%':'—',+(balance-cfg.cash).toFixed(2),dd.toFixed(2)+'%',data[end-1][0],reason||'完了',L.filter(r=>Date.parse(r[3])-Date.parse(r[0])!==60000*n).length,L]
 })}""",[n,i])
    for label,r in zip(['自動選定','方向予測','期待損益'],out):
     log=r.pop();print(n,m,label,*r);w.writerow([n,m,label,*r]);v.writerows([n,m,label,*row] for row in log)
 tab.evaluate("$('cost').value=0.2;$('mode').selectedIndex=0")
 for n in series:print(n,tab.evaluate("n=>{month(n);return [sim.log.length,sim.result.balance-cfg.cash,sim.result.reason]}",n))
