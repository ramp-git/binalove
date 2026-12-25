import pandas as pd,numpy as np,json
from pathlib import Path
r=Path(__file__).parent
a=pd.read_csv(r/'signals.csv');b=pd.read_csv(r/'months.csv')
s=np.random.default_rng(5).integers(0,22,(10000,22))
ci=[]
for market,g in b.groupby('商品'):
 base=g[g.方式=='固定'].損益.to_numpy()
 for m,h in g.groupby('方式'):
  p=h.損益.to_numpy()
  ci.append([market,m,(p-base).sum(),*np.quantile((p-base)[s].sum(1),[.025,.975])])
pd.DataFrame(ci,columns=['商品','方式','全件損益差','2.5%','97.5%']).to_csv(r/'uncertainty.csv',index=False,encoding='utf-8-sig')
page="""<!doctype html><html lang=ja><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>米ドル円 ｜ 5分足検証</title>
<style>body{margin:3vw auto;padding:0 3vw;max-width:1100px;background:#eff4f6;color:#15384b;font:15px/1.7 system-ui}header,section{background:white;padding:22px;border-radius:16px;margin:16px 0}header{background:#10344a;color:white}small{color:#89efce}h1,h2{margin:4px 0}h2{font-size:19px}select{font:inherit;background:white;border:1px solid #bed2dc;border-radius:8px;padding:8px;margin:5px}table{width:100%;text-align:right;white-space:nowrap;border-collapse:collapse}td,th{padding:8px;border-bottom:1px solid #eee}div{overflow:auto}i{display:inline-block;height:12px}article{display:grid;grid-template-columns:75px 55px 93px 1fr;align-items:center;text-align:right;gap:6px;font-variant-numeric:tabular-nums}em{font-style:normal;color:#007660}strong{color:#b3432b}</style>
<header><small>USD / JPY　　5 MIN　　2025.01 – 2026.10</small><h1>5分足の再学習を検証</h1>米ドル／円の終値から5分先の値動きを検証。実口座への注文はありません。</header>
<section><h2>取引条件と成績</h2><select id="asset"><option>バイナリー</option><option>FX 2銭</option><option>FX 0.2銭</option></select>
<select id="year"><option value="">22か月通算</option><option>2025</option><option>2026</option></select>
<select id="size"><option value="1">購入額 1,000円</option><option value=".5">購入額 500円</option></select>
<div><table><thead><tr><th>方式<th>全件数<th>全勝率<th>全件損益<th>停止適用件数<th>適用後勝率<th>適用後損益<th>最大下落率※<th>終了</thead><tbody id="table"></tbody></table></div>
<p>各期間の開始残高は10万円。8連敗または最高確定残高から10％下落で停止。年を選ぶと残高や連敗数もリセットします。※停止適用時の値。全件損益は資金制限なしの参考値です。勝率は損益ゼロも分母に含めます。</p></section>
<section><h2>月別の損益</h2><select id="which"></select><select id="rule"><option>停止適用</option><option>全件</option></select><p id="note"></p><main></main></section>
<section><h2>検証条件</h2><p>固定は2023〜24年の5分足で学習した前回モデル。月次は同じロジスティック回帰を直近12か月で月初に再学習。複数足は1分足と15分足の変化幅も追加。決定木は複数足の勾配ブースティング。平均は複数足と決定木の上昇スコアの平均です。</p>
<p>自動選択は固定以外の4方式を直前6か月で比較し、50件以上で全損益から最大下落額の半分を引いた値が正の最上位を翌月に採用。該当なしなら見送りします。購入額500円は事後の感度分析です。</p>
<p>5分前までの確定情報で予測し、上昇スコア55%超で買い、45%未満で売り。5分後に決済。時刻は日本時間。直前41区間から決済まで連続する足に限定。欠損は事後除外しています。バイナリーは純益80%、同値返金。FXは1,000通貨で表示額は往復コスト。実際の業者の判定値、約定遅延、変動スプレッドは未反映です。</p>
<p>対象期間の成績をすでに見た後の探索的検証です。実運用の優位性は未確認です。別紙 uncertainty.csv は同じ月を固定方式と組にして22か月分を復元抽出した損益差の分布（1万回）。月を独立と仮定し、複数比較の補正はしていません。</p></section>
<script>
const raw=DATA,q=id=>document.getElementById(id),names=['固定','月次','複数足','決定木','平均','自動選択']
q('which').innerHTML=names.map(n=>'<option>'+n+'</option>').join('');q('which').selectedIndex=1
const yen=x=>'<'+(x<0?'strong':'em')+'>'+x.toLocaleString('ja')+'円</'+(x<0?'strong':'em')+'>'
function metrics(a){return [a.length,a.length?(100*a.filter(r=>r[3]>0).length/a.length).toFixed(2)+'%':'—',yen(a.reduce((v,r)=>v+r[3],0))]}
function draw(){
 let asset=q('asset').value,year=q('year').value
 q('size').hidden=asset!='バイナリー'
 q('table').innerHTML=names.map(name=>{
 let rows=raw.filter(r=>r[0]==asset&&r[1]==name&&r[2].startsWith(year)).map(r=>[...r.slice(0,3),r[3]*(q('size').hidden?1:+q('size').value)])
 let cash=100000,peak=cash,dd=0,seq=0,kept=[],status=rows.length?'完了':'見送り'
 for(let r of rows){let v=r[3];cash+=v;peak=Math.max(cash,peak);dd=Math.max(dd,100*(peak-cash)/peak);seq=v<0?seq+1:0;kept.push(r);if(dd>=10||seq>=8){status=dd>=10?'下落率':'連敗';break}}
 if(name==q('which').value){
 let selected=q('rule').selectedIndex?rows:kept
 q('note').textContent=asset+'　'+name+'　'+selected.length+'件　最終取引 '+(selected.at(-1)?.[2]||'なし')
 let m=Array.from({length:22},(_,i)=>(2025+Math.floor(i/12))+'-'+String(i%12+1).padStart(2,'0')).filter(k=>k.startsWith(year)).map(k=>{let v=selected.filter(r=>r[2].startsWith(k));return [k,v.length,v.reduce((x,r)=>x+r[3],0)]})
 let max=Math.max(1,...m.map(v=>Math.abs(v[2])))
 q('rule').title='停止後の月は取引なし'
 document.querySelector('main').innerHTML=m.map(([k,n,x])=>'<article><span>'+k+'</span><span>'+n+'件</span><span>'+yen(x)+'</span><i style="width:'+100*Math.abs(x)/max+'%;background:'+(x<0?'#c97760':'#138579')+'"></i></article>').join('')
 }
 return '<tr><td>'+[name,...metrics(rows),...metrics(kept),dd.toFixed(2)+'%',status].join('<td>')+'</tr>'
 }).join('')
}
document.onchange=draw;draw()
</script></html>"""
(r/'five.html').write_text(page.replace('DATA',a[['market','model','entry','pnl']].to_json(orient='values')))
