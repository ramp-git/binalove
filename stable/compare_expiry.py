"""Compare identical risk rules for all holding periods, using JST bar ends."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent
months = pd.period_range('2025-01', '2026-10', freq='M').astype(str)


def simulate(rows, minutes):
    cash = peak = 100000
    dd = losses = 0
    status = '完了'
    available = pd.Timestamp.min
    trades = []
    for entry, row in rows.iterrows():
        if entry < available:
            continue
        available = entry + pd.Timedelta(minutes=minutes)
        move = row.change * row.direction
        pnl = 400 if move > 0 else -500 if move < 0 else 0
        cash += pnl
        peak = max(cash, peak)
        dd = max(dd, 100*(peak-cash)/peak)
        losses = losses+1 if pnl < 0 else 0
        trades.append([entry, available, int(row.direction), pnl, cash])
        if dd >= 10 or losses >= 8:
            status = '下落率' if dd >= 10 else '連敗'
            break
    trades = pd.DataFrame(trades, columns=['entry','exit','direction','pnl','balance'])
    assert not trades.empty
    assert (trades.entry.iloc[1:].values >= trades.exit.iloc[:-1].values).all()
    pnl = trades.groupby(trades.entry.dt.strftime('%Y-%m')).pnl.sum().reindex(months,fill_value=0)
    assert pnl.sum() == cash-100000
    return trades, pnl, round(dd,2), status


def evaluate():
    summary, monthly, log = [], [], []
    for bars in (1,2,3):
        d = pd.read_csv(ROOT/f'scores-{bars}.csv.gz',index_col=0,parse_dates=True)
        assert d.index.is_monotonic_increasing and d.index.is_unique
        for col in ['monthly','weekly']:
            d[col] = (d[col]>.55).astype(int) - (d[col]<.45).astype(int)
        agree = d.monthly.where(d.monthly==d.weekly,0)
        for name, direction in [('月次',d.monthly),('週次',d.weekly),('両者一致',agree),
                                ('一致＋トレンド',agree.where(d.er>=.35,0))]:
            rows = d.assign(direction=direction).loc[direction!=0]
            a,p,dd,status = simulate(rows,bars*5)
            wins = int((a.pnl>0).sum())
            key = [bars*5,name]
            summary.append(key+[len(a),wins,(a.pnl==0).sum(),round(wins*100/len(a),2),
                                p.sum(),dd,p.iloc[:12].sum(),p.iloc[12:].sum(),p.iloc[:20].sum(),status])
            monthly.append(key+list(p))
            log.append(a.assign(minutes=bars*5,model=name))
    assert summary[0][2:7:4] == [462,14400]
    for filename,table in [
        ('expiry',pd.DataFrame(summary,columns='分 方式 件数 勝 返金 勝率 損益 最大下落率 2025 2026 直近2月除外 終了'.split())),
        ('expiry_months',pd.DataFrame(monthly,columns=['分','方式',*months])),
        ('expiry_trades',pd.concat(log))]:
        table.to_csv(ROOT/(filename+'.csv'),index=False,encoding='utf-8-sig')


if __name__=='__main__':
    evaluate()
