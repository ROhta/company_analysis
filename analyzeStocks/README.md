## 概要

- [J-Quants API](https://jpx.gitbook.io/j-quants-ja/api-reference) V2 を使用して、株の分析を行う
- 配当を出すプライム/スタンダード銘柄について、**指定日（権利確定日の2営業日前＝権利付最終日）の終値に対し、以降10営業日以内の最安値が95%未満**になった銘柄を抽出する
- データ取得・判定をすべて J-Quants API V2 内で完結する（外部サイトのスクレイピングなし）

## 用意するもの

- Python 3（**標準ライブラリのみ**。第三者パッケージのインストール不要）
- J-Quants APIの**APIキー**（[J-Quants Dashboard](https://jpx-jquants.com/dashboard/menu/?lang=ja)で発行）
  - 発行後、環境変数に設定する: `export JQUANTS_API_KEY=<発行したキー>`
  - APIキーに有効期限はない

## 使い方

```sh
export JQUANTS_API_KEY=<発行したキー>
cd analyzeStocks   # （任意）リポジトリ直下から python3 analyzeStocks/screen_dividend_drop.py ... でも可。import・キャッシュはスクリプト基準でCWDに依存しない

# Free プランの場合（既定・十分遅いペース）
python3 screen_dividend_drop.py --month 2025-09 --plan free

# Light 以上（60/分・快適）
python3 screen_dividend_drop.py --month 2025-09 --plan light
```

| オプション | 既定 | 説明 |
|---|---|---|
| `--month` | 約4ヶ月前 | 対象の権利確定月（YYYY-MM）。未指定時はデータ提供範囲内で安全な直近月を概算採用し警告を表示 |
| `--threshold` | `0.95` | 指定日終値に対する比較割合 |
| `--window` | `10` | 指定日以降に最安値を探す営業日数 |
| `--limit` | なし(全件) | 候補barsの処理数を制限（開示日スキャンのコール数は減らない）。規模が大きい月での動作確認用 |
| `--plan` | `free` | 契約プラン（free/light/standard/premium）。プラン別の安全なレートを自動適用（free=0.08, light=0.9, standard=1.8, premium=8.0 req/sec）。Freeは既定で十分遅いペース。Light以上は `--plan light` 等を指定 |
| `--max-rps` | なし（--planから決定） | APIリクエストの最大レート（秒あたり）を直接指定。指定した場合は `--plan` より優先 |
| `--no-cache` | なし（キャッシュ有効） | ディスクキャッシュ（`analyzeStocks/.jq_cache/`）を無効化する |
| `--csv` | なし | 該当銘柄（コード/銘柄名/市場/指定日）をCSV出力（Excel向けにBOM付きUTF-8） |
| `--retry` | なし | 一時エラー(exit 2: レート制限等)のとき自動で待って再試行し、完走するまで繰り返す（キャッシュで続きから） |
| `--retry-wait` | `360` | `--retry` 時の再試行間隔（秒） |

- 該当銘柄は標準出力へ、進捗・情報・エラーは標準エラー出力へ出る（`... | grep`等で該当行のみ扱える）。

### 終了コード

| コード | 意味 |
|---|---|
| `0` | 成功 |
| `1` | 恒久エラー（対象月が範囲外・空ユニバース・形式異常など。再試行しても直らない） |
| `2` | 一時エラー（レート制限・ネットワーク。時間をおいて再試行すれば回復しうる） |

### 完走するまで自動再実行（Free向け）

Freeはレート制限で途中停止しやすい。`--retry` を付けると、一時エラー(exit 2)のたびに
`--retry-wait` 秒（既定360）待って自動再試行し、**キャッシュで続きから**進めて完走する。
成功(0)で終了・恒久エラー(1: 範囲外の月など)で中止する（無限ループしない）。

```sh
export JQUANTS_API_KEY=<発行したキー>
cd analyzeStocks
python3 screen_dividend_drop.py --month 2025-12 --limit 10 --retry
python3 screen_dividend_drop.py --month 2025-09 --retry --retry-wait 300
```

Freeでは数回の再試行に分かれて完走するため放置運用（夜間など）に向く。
セッションに依存させず確実に放置したい場合は `nohup python3 screen_dividend_drop.py --month 2025-12 --retry > run.log 2>&1 &` も可。

## 仕組み

1. `/fins/summary`（決算サマリ）を開示日（平日）で反復取得し、配当を出すFY（期末 `DivFY`）・2Q（中間 `Div2Q`）から権利確定日(`CurPerEn`)を導出
2. 指定日 = 権利確定日の **2営業日前**（営業日は株価系列から判定。別途のカレンダーAPI・祝日ライブラリは不要）
3. `/equities/master` で市場区分(`MktNm`)・銘柄名(`CoName`)を付与（プライム/スタンダードのみ）
4. `/equities/bars/daily` で指定日終値と以降の営業日の最安値を比較し、`min < threshold × 指定日終値` を抽出

## 注意事項

- **データ提供範囲**: 取得できる日付範囲は契約プランに依存する（ローリング。例: 約2年・直近約12週は未提供）。`--month` がこの範囲外だと結果が空、またはAPIの範囲外メッセージが `[error]` で表示される。
- **レート制限**: Freeプランは5リクエスト/分（0.08 req/sec）で非常に遅い。初回スキャンには数分かかり、レート超過で中断してもキャッシュにより**再実行で続きから再開**できる（`--retry` で自動再試行も可）。快適に使うなら Light 以上（60/分・データ範囲は同じ2年）を推奨（`--plan light`）。人気月（3月・9月決算が集中）は候補が多くAPIコールが大量になるため、`--limit` で件数を絞ることも有効。本ツールは 429 received 時に指数バックオフで再試行するが、プランのクォータ枠の回復には時間がかかる場合がある。なお、`--limit` を指定しても開示日スキャン（約44コール/月、対象月末+60日に短縮）は減らないことに注意。
- **対象ユニバース**: 「配当を出す銘柄」が対象。優待のみ・無配当の銘柄は対象外（J-Quantsの配当エンドポイント `/fins/dividend` はプランによっては利用不可のため、`/fins/summary` から導出している）。
- **権利確定日の近似**: 権利確定日（基準日）は決算サマリの会計期末日 `CurPerEn` で近似している。基準日が期末と異なる稀な銘柄（中間配当の実際の基準日が 9/30 以外など）では指定日の算出がズレる場合がある。
- **終値**: 調整前の生値（V2の `C`）で比較する。株式分割・併合をまたぐ期間では調整後終値（`AdjC`）の利用も検討すること。

## 公表イベント後の下落スクリーニング（screen_incident_drop.py）

- サイバー攻撃・情報漏洩などの公表イベントについて、**公表直前営業日の終値に対し、公表日以降10営業日（`--window` で変更可）以内の最安値までの下落率** を算出し、下落幅の大きい順に Markdown 表で出力する
- 入力は事例CSV（列: `code,announce_date[,name]`）。配当版と違いイベントは外部（調査）から与える。下落判定は配当版と同じ `calendar_logic.analyze_drop` を使う
- 対象市場は限定しない（全上場銘柄が対象になりうるため）

```sh
export JQUANTS_API_KEY=<発行したキー>
cd analyzeStocks
python3 screen_incident_drop.py --input incidents.csv --plan free
```

### GitHub Actions 連携

ラベル `incident-drop` の Issue を起票すると、ワークフロー `incident-screening` が起動し、Issue本文の ```csv ブロックを入力として実行結果（ランキング）を Issue コメントに投稿する。前提として、リポジトリの Secrets に `JQUANTS_API_KEY` の登録が必要。手動での再実行は Actions の workflow_dispatch（Issue番号を指定）からも可能。

## テスト

```sh
cd analyzeStocks && python3 -m unittest discover -p 'test_*.py' -v
```

- `calendar_logic.py`（純粋関数）・`jquants_client.py`（APIクライアント）・`screening.py`（両スクリーニングの共通処理）・`screen_dividend_drop.py`（統合）・`screen_incident_drop.py`（統合）に対する単体テスト。ネットワーク非依存（クライアントは transport 注入でモック）。

## 今後の開発検討事項

- 会計カレンダー（Code→権利確定月）のローカルキャッシュによる開示日スキャンの省コール化
- 調整後終値（`AdjC`）での判定オプション
