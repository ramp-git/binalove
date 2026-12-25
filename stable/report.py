from pathlib import Path
import pandas as pd,numpy as np
R=Path(__file__).parent
s=pd.read_csv(R/'summary.csv')
v=pd.read_csv(R/'monthly.csv').set_index('方式')
a=pd.read_csv(R/'trades.csv')
assert (s.損益.values==v.sum(axis=1).values).all()
assert (s.損益.values==a.groupby('方式').損益.sum().reindex(s.方式).values).all()
sim=np.random.default_rng(42).integers(0,22,(10000,22))
s['8月まで']=v.iloc[:,:20].sum(axis=1).values
s['必要純益率']=[round(100*(q.損益<0).sum()/(q.損益>0).sum(),2) if (q.損益>0).any() else None for q in [a[a.方式==k] for k in s.方式]]
delta=(v-v.iloc[0]).values
s['差下限'],s['差上限']=np.quantile(delta[:,sim].sum(axis=2),[.025,.975],axis=1)
s.to_csv(R/'robustness.csv',index=False,encoding='utf-8-sig')
print(s.iloc[[0,2,8,10],-4:])
html="""<!doctype html><html lang=ja><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>米ドル円｜5分足の安定性</title>
<style>body{background:#edf3f6;color:#143249;font:15px/1.75 system-ui;margin:3vw auto;padding:2vw;max-width:1130px}header,section{padding:22px;margin-bottom:16px;background:white;border-radius:16px}header{background:#113049;color:white}small{color:#79dfc8;letter-spacing:2px}h1,h2{margin:4px 0}h2{font-size:19px}select{font:inherit;padding:7px;background:white;color:inherit;border:1px solid #96b1bf;border-radius:6px;margin:5px}div{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;text-align:right;font-variant-numeric:tabular-nums}th,td{padding:7px;border-bottom:1px solid #e2ebee}td:first-child,th:first-child{text-align:left}tr:hover,.pick{background:#dcf5f0}em{color:#087564;font-style:normal}strong{color:#ae3d28}article{display:grid;grid-template-columns:73px 1fr 90px;align-items:center;gap:8px;text-align:right}i{display:block;height:13px}article div{background:linear-gradient(90deg,transparent 49.8%,#aabcc5 50%,transparent 50.2%)}summary{cursor:pointer}</style>
<header><small>USD / JPY　　5 MIN　　2025.01 – 2026.10</small><h1>利益はいつ生まれたか</h1>月次の基準モデルは22か月で＋14,400円。最後の2か月を除くと−700円でした。勝率と通算利益の両方で基準を上回った候補はありません。</header>
<section><h2>16条件の比較</h2>仮想資金10万円・購入額500円・純益率80％・同値返金。最高確定残高から10％下落または8連敗で停止します。全条件が期間末まで継続しました。
<div><table><thead><tr><th>方式<th>件数<th>勝率<th>通算損益<th>最大下落率<th>2025年<th>2026年1〜10月<th>最後の2か月を除外</thead><tbody id="rows"></tbody></table></div></section>
<section><h2>月ごとの損益</h2><select id="sel"></select><p id="note"></p><main></main></section>
<section><h2>取引を絞る前の傾向</h2><select id="freq"><option>月次</option><option>週次</option></select><select id="group"><option value="session">日本時間</option><option value="trend">相場</option><option value="band">予測スコア（%）</option><option value="shock">急変の有無</option></select>
<div><table><thead><tr><th>年<th>分類<th>件数<th>勝率<th>損益</thead><tbody id="parts"></tbody></table></div></section>
<section><h2>判定の根拠と限界</h2>
<p>2025年に60件以上かつ上半期・下半期がともに黒字の候補は週次・トレンド限定だけです。上半期＋2,000円、下半期＋800円。2026年1〜10月も＋4,000円でした。期間全体の結果を過去に確認済みで、条件選びも含めた探索的検証です。</p>
<p>各月初または月曜の直前12か月でロジスティック回帰を再学習。1・5・15分足の確定情報で5分後に入り、その5分後に決済。前回と同じく直前41区間から決済まで5分足が連続する場合を対象に、欠損を事後除外。勝率は返金を含む全件が分母です。実際の判定価格や購入条件は未反映です。</p>
<details open><summary>追加条件はそれぞれ単独で比較</summary>
<ul><li>基準は選んだ方向のスコアが55％超。57.5％と60％にも変更。確率の校正はしていません。</li>
<li>直近20本の純変動の絶対値÷各変動の絶対値合計が0.35以上ならトレンド、0.2未満ならレンジ。</li>
<li>急変回避では直前の値幅がその前20本の平均絶対変動幅の3倍超なら見送り。</li>
<li>3連敗ごとに決済から24時間休止。連敗数は引き継ぎます。</li>
<li>時間帯選別は日本時間を6時間ずつ区分。2025年以降で直前6か月に20件以上かつ赤字の区分を翌月見送ります。</li></ul></details>
<p>損益差の参考範囲は、基準と同じ月を組にして22か月分を復元抽出した1万回の中央95%。月同士の依存や多重比較は補正していません。必要純益率は同じ勝敗で損益がゼロになる勝ち1件の利益率です。</p></section>
<script>
const s=SUM,m=MONTH,g=GROUP,$=id=>document.getElementById(id)
const yen=n=>{let k=n<0?'strong':'em';return '<'+k+'>'+Math.round(n).toLocaleString('ja')+'円</'+k+'>'}
$('sel').innerHTML=s.map(r=>'<option>'+r[0]+'</option>').join('')
function draw(){
let j=$('sel').selectedIndex,a=s[j],v=m[j]
$('rows').innerHTML=s.map((r,i)=>'<tr class="'+(i==j?'pick':'')+'"><td>'+[r[0],r[1],r[2]+'%',yen(r[3]),r[4]+'%',yen(r[10]),yen(r[13]),yen(r[16])].join('<td>')+'</tr>').join('')
$('note').innerHTML='黒字 '+a[5]+'か月 ／ 赤字 '+a[6]+'か月 ／ 最良月を除くと '+yen(a[7])+' ／ 必要純益率 '+(a[17]==null?'算出不可':a[17]+'%')+'<br>月次・基準との差の参考範囲　'+yen(a[18])+' 〜 '+yen(a[19])
let max=Math.max(1,...v.map(Math.abs))
document.querySelector('main').innerHTML=v.map((x,i)=>'<article><span>'+(2025+Math.floor(i/12))+'年'+(i%12+1)+'月</span><div><i style="background:'+(x<0?'#c66750':'#108a74')+';margin-left:'+(50+50*Math.min(0,x)/max)+'%;width:'+Math.abs(x)*50/max+'%"></i></div>'+yen(x)+'</article>').join('')
$('parts').innerHTML=g.filter(r=>r[0]==$('freq').value&&r[2]==$('group').value).map(r=>'<tr><td>'+[r[1],r[2]=='session'?['0〜5時','6〜11時','12〜17時','18〜23時'][r[3]]:r[2]=='shock'?(r[3]=='True'?'急変':'通常'):r[3],r[4],r[5]+'%',yen(r[6])].join('<td>')+'</tr>').join('')
}
document.onchange=draw;draw()
</script></html>"""
for k,x in [('SUM',s),('MONTH',v),('GROUP',pd.read_csv(R/'groups.csv'))]:html=html.replace(k,x.to_json(orient='values'))
(R/'stability.html').write_text(html)
