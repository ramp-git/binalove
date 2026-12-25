"""Download one UTC month of JPY BID M1 history or read local files."""
import argparse, calendar, csv, datetime as dt, io, json, lzma, struct, time, zipfile
from pathlib import Path
from html.parser import HTMLParser
from urllib.request import build_opener, HTTPCookieProcessor, Request
from urllib.parse import urlencode
from urllib.error import HTTPError

ROOT=Path(__file__).resolve().parent
MIN=dt.timedelta(minutes=1)
session=build_opener(HTTPCookieProcessor())

class Token(HTMLParser):
    value=None
    def handle_starttag(self, tag, attrs):
        d=dict(attrs)
        if tag=='input' and d.get('id')=='tk':
            self.value=d.get('value')

def get(req):
    with session.open(req,timeout=45) as resp:
        return resp.read()

def hist_zip(pair,y,m):
    monthly=y==dt.datetime.utcnow().year
    period=f'{y}/{m}' if monthly else str(y)
    url='https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/'+pair.lower()+'/'+period
    parser=Token()
    parser.feed(get(url).decode('utf8','replace'))
    if not parser.value:
        raise ValueError('HistDataの取得フォームを確認できません。保存済みZIPも利用できます')
    params=dict(tk=parser.value,date=y,datemonth=f'{y}{m:02}' if monthly else y,
                platform='ASCII',timeframe='M1',fxpair=pair)
    return get(Request('https://www.histdata.com/get.php',urlencode(params).encode(),{'Referer':url}))

def hist_rows(blob,pair):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        files=[n for n in z.namelist() if pair+'_M1' in n.upper() and n.lower().endswith('.csv')]
        if not files: raise ValueError('指定ペアのASCII M1 CSVがありません')
        for name in files:
            with z.open(name) as fh:
                for row in csv.reader(io.TextIOWrapper(fh,encoding='utf-8-sig'),delimiter=';'):
                    if not row: continue
                    stamp,o,h,l,c,*_=row
                    t=dt.datetime.strptime(stamp,'%Y%m%d %H%M%S')+dt.timedelta(hours=5)
                    yield t,tuple(map(float,(o,h,l,c)))

def duka_rows(blob,day):
    if not blob:return
    raw=lzma.decompress(blob)
    for sec,o,c,l,h,_ in struct.iter_unpack('>5If',raw):
        if sec>=86400 or sec%60:raise ValueError('BI5時刻異常')
        yield day+dt.timedelta(seconds=sec),tuple(v/1000 for v in (o,h,l,c))

def collect(source,pair,start,end,local):
    if source=='histdata':
        # HistData uses fixed EST. UTC month start can fall in the prior archive.
        if local:
            for path in local: yield from hist_rows(path.read_bytes(),pair)
            return
        seen=set()
        for date in (start-dt.timedelta(hours=5),start):
            key=(date.year,date.month if date.year==dt.datetime.utcnow().year else 0)
            if key in seen:continue
            seen.add(key)
            yield from hist_rows(hist_zip(pair,date.year,date.month),pair)
    else:
        day=start
        while day<end:
            if local:
                path=local[0]/f'{day:%Y-%m-%d}.bi5'
                blob=path.read_bytes() if path.exists() else b''
            else:
                url=f'https://datafeed.dukascopy.com/datafeed/{pair}/{day.year}/{day.month-1:02}/{day.day:02}/BID_candles_min_1.bi5'
                try:blob=get(url)
                except HTTPError as e:
                    if e.code!=404:raise
                    blob=b''
                time.sleep(.3)
            yield from duka_rows(blob,day)
            day+=dt.timedelta(days=1)

def export(rows,source,pair,start,end,root=ROOT):
    rates={}
    for t,bar in rows:
        if not start<=t<end: continue
        o,h,l,c=bar
        if t.second or not (0<l<=min(o,c)<=max(o,c)<=h<10000) or rates.setdefault(t,bar)!=bar:
            raise ValueError(f'価格・時刻・重複異常 {t}')
    if not 120<=len(rates)<=50000:raise ValueError(f'{len(rates)}件。120〜50000件が必要です')
    dates=sorted(rates)
    gaps=sum(b-a!=MIN for a,b in zip(dates,dates[1:]))
    missing=[str((start+dt.timedelta(days=i)).date()) for i in range((end-start).days)
             if (start.weekday()+i)%7<5 and (start+dt.timedelta(days=i)).date() not in {t.date() for t in dates}]
    stamp=lambda t:(t+dt.timedelta(hours=9,minutes=1)).strftime('%Y-%m-%d %H:%M')
    name=f'{source}-{pair}-{start:%Y-%m}'
    summary=f'{name} BID 1分足・終了時刻 JST ／ 間隔の空き {gaps}箇所 ／ 平日全欠損 '+(', '.join(missing) or 'なし')
    text=''.join(f'{stamp(t)},{rates[t][3]}\n' for t in dates)
    code=f"""$('pair').value='{pair[:3]}'
restore()
$('method').selectedIndex=2
loadData({json.dumps(text)},{json.dumps(summary)})"""
    page=(root/'trade.html').read_text(encoding='utf8').replace('// MINUTE_DATA',code)
    (root/(name+'.html')).write_text(page,encoding='utf8')
    (root/(name+'.csv')).write_text('datetime,close\n'+text,encoding='utf8')
    with (root/(name+'-ohlc.csv')).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['datetime','open','high','low','close'])
        for t in dates:w.writerow([stamp(t),*rates[t]])
    print(summary,len(dates),'件',name+'.html')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source',choices=['dukascopy','histdata'])
    ap.add_argument('month',help='YYYY-MM UTC')
    ap.add_argument('--pair',choices=['USDJPY','EURJPY','GBPJPY','AUDJPY'],default='USDJPY')
    ap.add_argument('--local',type=Path,nargs='+')
    a=ap.parse_args()
    try:
        start=dt.datetime.strptime(a.month,'%Y-%m')
        end=start+dt.timedelta(days=calendar.monthrange(start.year,start.month)[1])
        if end>dt.datetime.utcnow():raise ValueError('終了した月を選択してください')
        export(collect(a.source,a.pair,start,end,a.local),a.source,a.pair,start,end)
    except (OSError,ValueError,zipfile.BadZipFile,lzma.LZMAError,struct.error) as e:
        raise SystemExit(f'取得・変換失敗 {e}')
