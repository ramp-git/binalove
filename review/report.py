from pathlib import Path
import csv,json
r=Path(__file__).parent
def read(s):
 return list(csv.reader((r/(s+'.csv')).read_text(encoding='utf-8-sig').splitlines()))[1:]
page="""<!doctype html><html lang=ja><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>米ドル／円 分足検証</title><style>
body{background:#eff4f5;color:#183747;max-width:1080px;margin:4vh auto;padding:2vw;font:15px/1.7 system-ui}header,section{background:white;padding:22px;border-radius:16px;margin-bottom:16px}header{background:#13384a;color:white}small{color:#8de4cd}h1,h2{margin:6px 0}h2{font-size:19px}select{font:inherit;padding:8px;border:1px solid #abbcc4;border-radius:8px;background:white;margin:6px}table{width:100%;text-align:right;white-space:nowrap;border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{padding:8px;border-bottom:1px solid #eee}div{overflow:auto}.neg{color:#ae3e26}.pos{color:#05755d}tr:hover{background:#eff8fa}article{display:flex;align-items:center;gap:12px}i{display:block;min-width:1px;height:14px}b{width:100px;text-align:right}</style>
<header><small>USD / JPY　　HISTDATA　　2023 — 2026</small><h1>分足での売買検証</h1>2025年の選定結果は全商品で見送り。以下は各候補を仮に運用した場合の比較です。</header>
<section><h2>時間足と売買ルール</h2><select id="phase"><option value="2026">2026年1〜10月 ｜ 検証</option><option value="2025">2025年 ｜ 選定</option><option value="11月参考">2026年11月前半 ｜ 参考</option></select>
<select id="market"><option>バイナリー</option><option>FX 2銭</option><option>FX 0.2銭</option></select>
<div><table><thead><tr><th>分足<th>戦略<th>全件<th>勝率<th>全件損益<th>停止適用件数<th>停止適用損益<th>最大下落率※<th>終了</thead><tbody id="body"></tbody></table></div>
<p>※ 最大下落率は停止適用時。各期間の初期資金は10万円。8連敗または最高確定残高から10％下落で停止します。全件損益は停止せず全シグナルを合計した比較値で、資金不足を考慮していません。勝率の分母は損益ゼロを含む全件です。</p></section>
<section><h2>2026年1〜10月の月別損益 ｜ 停止なし</h2>
<select id="asset"><option>バイナリー</option><option>FX 2銭</option><option>FX 0.2銭</option></select><select id="frame"><option>5</option><option>1</option><option>15</option></select>分足<select id="model"><option>方向予測</option><option>RSI逆張り</option><option>MACD順張り</option></select><main></main></section>
<section><h2>計算条件と読み方</h2>
<p>HistDataの14ファイルから同一時刻の587行をすべて除外。1分足1,390,118本、5分足275,670本、15分足90,485本。固定ESTを日本時間の終了時刻に変換し、全ての1分足がそろう区間のみ集約。直前41区間から決済まで連続する箇所に限定しました。欠損を事後に除外した参考検証です。</p>
<p>方向予測は2023〜24年の同値を除くデータで時間足ごとにロジスティック回帰を学習。RSI、ボリンジャーバンドの標準化偏差、MACD、値動き、時刻を使い、上昇スコア55％超で買い、45％未満で売り。RSI逆張りは14本RSIと20本の±2標準偏差、MACD順張りはMACDとヒストグラム、5本・15本の変化方向が一致することを条件にしています。</p>
<p>2025年の全件が100件以上で、全件損益から最大下落額の半分を引いた値が正の候補のみ採用。2026年には再調整していません。11月は既に別のモデルで検証したため別集計です。以前の逐次更新モデルとは学習方法が異なります。</p>
<p>直前の足までで予測し、次の終値で入り、さらに次の終値で決済。FXは1,000米ドル、表示は往復コスト。バイナリーは購入額1,000円、的中時純益800円、同値返金。実際の判定価格や変動スプレッド、約定遅延は未反映です。</p></section>
<script>
const rows=DATA,months=MONTH,q=id=>document.getElementById(id).value
function money(n){return '<span class="'+(n<0?'neg':'pos')+'">'+Number(n).toLocaleString('ja')+'円</span>'}
function draw(){
document.getElementById('body').innerHTML=rows.filter(r=>r[0]==q('phase')&&r[1]==q('market')).map(r=>'<tr><td>'+[r[2],r[3],r[4],(100*r[5]/r[4]).toFixed(1)+'%',money(r[8]),r[11],money(r[12]),r[13]+'%',r[14]].join('<td>')+'</tr>').join('')
let a=months.filter(r=>r[1]==q('asset')&&r[2]==q('frame')&&r[3]==q('model')),max=Math.max(1,...a.map(r=>Math.abs(r[8])))
document.querySelector('main').innerHTML=Array.from({length:10},(_,i)=>{let r=a.find(v=>v[4]==i+1),n=r?+r[8]:0;return '<article><b>'+(i+1)+'月</b><b>'+money(n)+'</b><i style="background:'+(n<0?'#cc755c':'#128977')+';width:'+Math.abs(n)*55/max+'%"></i>'+(r?r[5]:0)+'件</article>'}).join('')
}
document.onchange=draw;draw()
</script></html>"""
(r/'report.html').write_text(page.replace('DATA,months=MONTH',json.dumps(read('summary'))+',months='+json.dumps(read('monthly'))))
