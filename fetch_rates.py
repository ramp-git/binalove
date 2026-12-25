"""Python 3.9+  python fetch_rates.py --days 10 --minutes 5"""
import argparse, datetime as dt, json, time, urllib.parse, urllib.request
from pathlib import Path

JST = dt.timezone(dt.timedelta(hours=9))
ROOT = Path(__file__).resolve().parent

def download(day, minutes, pair="USD"):
    query = urllib.parse.urlencode(dict(symbol=pair+"_JPY", priceType="BID",
                                      interval=f"{minutes}min", date=day.strftime("%Y%m%d")))
    url = "https://forex-api.coin.z.com/public/v1/klines?" + query
    with urllib.request.urlopen(url, timeout=20) as r:
        reply = json.load(r)
    if reply.get("status") != 0 or not isinstance(reply.get("data"), list):
        raise ValueError(str(reply)[:250])
    return reply["data"]

def build(days, minutes, fetch=download, root=ROOT,pair="USD"):
    now = dt.datetime.now(JST)
    last = (now - dt.timedelta(hours=6)).date()
    rates = {}
    for offset in reversed(range(days)):
        day = last - dt.timedelta(days=offset)
        if day.weekday() >= 5:
            continue
        for row in (download(day, minutes, pair) if fetch is download else fetch(day, minutes)):
            start = dt.datetime.fromtimestamp(int(row["openTime"])/1000, JST)
            end = start + dt.timedelta(minutes=minutes)
            if end > now:
                continue
            p = float(row["close"])
            if not 0 < p < 10000 or rates.setdefault(end,p) != p:
                raise ValueError("価格異常または重複の不一致")
        time.sleep(.3)
    if not 120 <= len(rates) <= 50000:
        raise ValueError(f"{len(rates)}件です。取得日数を調整してください")
    csv = ''.join(f'{t:%Y-%m-%d %H:%M},{rates[t]}\n' for t in sorted(rates))
    template = (root/'trade.html').read_text(encoding='utf8')
    injection = f"""$('pair').value='{pair}'
restore()
loadData({json.dumps(csv)},'GMOコイン BID {minutes}分足・終了時刻 JST')"""
    page = template.replace('// MINUTE_DATA',injection)
    (root/'minutes.csv').write_text('datetime,close\n'+csv,encoding='utf8')
    (root/'minutes.html').write_text(page,encoding='utf8')
    print(len(rates),'件を保存しました。minutes.html を開いてください。')

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--days',type=int,choices=range(1,46),default=14)
    ap.add_argument('--minutes',type=int,choices=[1,5,15],default=5)
    ap.add_argument('--pair',choices=['USD','EUR','GBP','AUD'],default='USD')
    args=ap.parse_args()
    try:
        build(args.days,args.minutes,pair=args.pair)
    except (ValueError, OSError, KeyError, TypeError) as e:
        raise SystemExit(f"取得に失敗しました。今回の結果は使用できません。{e}")
