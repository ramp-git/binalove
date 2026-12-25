from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import json,sys,statistics,re,datetime,subprocess,threading
ROOT=Path(__file__).resolve().parent
lock=threading.Lock()
panel="""<section><small>●　CLOUD PYTHON %s</small><h2>相場データを準備</h2>
<p>内蔵日足をPythonで集計し、下の売買シミュレーションで検証できます。</p>
<select id="currency"><option>USDJPY</option><option>EURJPY</option><option>GBPJPY</option><option>AUDJPY</option></select>
<button id="runpy">Pythonで日足を集計</button>
<div id="result" role="status" style="padding:12px;background:#edf8f5;border-radius:10px">実行待ち</div>
<details><summary>1分足の取得・CSV読み込み</summary>
<p>この環境では外部配信元への接続が制限されています。保存済みの日時・終値CSVも利用できます。</p>
<select id="provider"><option>dukascopy</option><option>histdata</option></select>
<input type="month" id="month" value="2025-12" style="display:inline;width:165px">
<button id="download">1分足を取得</button><button id="local">CSVを選択</button>
</details></section>"""%sys.version.split()[0]
js="""async function launch(kind){
 const out=$('result'),pair=$('currency').value
 out.textContent='Python 実行中…'
 try{
 const r=await fetch('/run',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({kind,pair,source:$('provider').value,month:$('month').value})})
 const x=await r.json()
 if(x.error)throw Error(x.error)
 if(x.path){location.href=x.path;return}
 $('pair').value=pair.slice(0,3);restore()
 out.textContent=x.summary
 }catch(e){out.textContent=e.message}
}
$('runpy').onclick=()=>launch('daily')
$('download').onclick=()=>launch('minute')
$('local').onclick=()=>{$('pair').value=$('currency').value.slice(0,3);restore();$('upload').click()}
"""
class Handler(BaseHTTPRequestHandler):
 def send(self,data,kind='application/json'):
    b=(json.dumps(data) if isinstance(data,dict) else data).encode()
    self.send_response(200);self.send_header('Content-Type',kind+'; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def do_GET(self):
    if self.path=='/':
        page=(ROOT/'trade.html').read_text().replace('</header>','</header>'+panel).replace('// MINUTE_DATA',js)
    elif re.fullmatch(r'/(dukascopy|histdata)-(USD|GBP|EUR|AUD)JPY-\d{4}-\d\d.html',self.path) and (ROOT/self.path[1:]).is_file():
        page=(ROOT/self.path[1:]).read_text()
    else:return self.send_error(404)
    self.send(page,'text/html')
 def do_POST(self):
    if self.path!='/run' or self.headers.get('Content-Type')!='application/json':return self.send_error(400)
    try:
        opts=json.loads(self.rfile.read(min(1024,max(0,int(self.headers['Content-Length'])))))
        pair=opts['pair']
        if pair not in ('USDJPY','EURJPY','GBPJPY','AUDJPY'):raise ValueError
        if opts['kind']=='daily':
            page=(ROOT/'trade.html').read_text()
            rates=page.split('const embedded=`')[1].split('`')[0] if pair=='USDJPY' else json.JSONDecoder().raw_decode(page.split('const daily={USD:embedded,...')[1])[0][pair[:3]]
            p=[float(line.split(',')[1]) for line in rates.strip().splitlines()]
            changes=[abs(a-b) for a,b in zip(p,p[1:])]
            return self.send(dict(summary=f'{pair}　{len(p):,}本　｜　平均日次変動幅 {statistics.mean(changes):.3f}円　｜　最大日次変動幅 {max(changes):.3f}円'))
        src,m=opts['source'],opts['month']
        if src not in ('dukascopy','histdata') or not re.fullmatch(r'20\d\d-\d\d',m):raise ValueError
        if not lock.acquire(False):return self.send(dict(error='取得中です'))
        try:
            run=subprocess.run([sys.executable,'history.py',src,m,'--pair',pair],cwd=ROOT,capture_output=True,timeout=120)
            if run.returncode:return self.send(dict(error='取得失敗。接続制限または対象月をご確認ください。 '+run.stderr.decode(errors='replace')[-150:]))
            self.send(dict(path=f'/{src}-{pair}-{m}.html'))
        finally:lock.release()
    except Exception:self.send(dict(error='処理できませんでした。入力内容を確認してください。'))
ThreadingHTTPServer(('127.0.0.1',3000),Handler).serve_forever()
