# binalove
バイナリー自動売買システム

## 為替検証室

米ドル円を中心としたFX・バイナリーオプションの仮想売買シミュレーター。実口座への発注機能はありません。

## すぐに見る

リポジトリをダウンロードして、各 HTML をブラウザで開きます。

| ファイル | 内容 |
|---|---|
| [trade.html](trade.html) | Ver.6。ECB参考値から算出した4通貨ペアの日足、CSV取り込み、バックテスト |
| [review/report.html](review/report.html) | 1分・5分・15分足の比較 |
| [five/five.html](five/five.html) | 5分足での複数モデル比較と購入額の感度分析 |
| [stable/stability.html](stable/stability.html) | 週次・月次学習と売買条件を組み合わせた16通りの検証 |
| [判定時間とモデル一致](stable/expiry.md) | 月次・週次の一致と5分・10分・15分判定の比較 |
| [archive](archive) | 過去の画面 Ver.1〜5 |

最新の5分足検証は2025年1月〜2026年10月の22か月。購入額500円・純益率80%の月次基準は462件、勝率58.66%、損益＋14,400円。最後の2か月を外すと−700円です。繰り返し検証した期間であり、実際の業者の判定価格や約定条件を再現していません。

## 起動と再現

Python 3.12 を想定。リポジトリ直下で次を実行します。

```sh
python -m pip install -r requirements.txt
python preview.py
```

ブラウザで http://127.0.0.1:3000/ を開きます。分足取得は外部通信が必要です。[取得・操作ガイド](README-ja.txt)も参照してください。模擬データによる変換テストは Chromium が /usr/bin/chromium にある環境で `python test_history.py` を実行します。

過去の分析を再計算すると付属の集計結果が更新されます。元の HistData ZIP、分足価格列、学習済みバイナリは同梱していません。配信元の利用条件に従い、USDJPYのGeneric ASCII M1（2023〜2025年の各年、2026年1〜11月の各月）を attachments/input/ に置いてください。元の11月分は13日までの部分データです。データ差やライブラリのバージョンにより結果が変わることがあります。

```sh
python reproduce.py
```

review/prepare.py は同一時刻を全件除外し、揃った足を日本時間の終了時刻に変換します。review、five、stable の順に分析します。stable/test.py は条件別の売買検証、stable/train.py は再学習用です。11月単独の参考分析は python analyze_nov.py で実行できます。stable の基準値チェックは保存時のデータ専用です。
