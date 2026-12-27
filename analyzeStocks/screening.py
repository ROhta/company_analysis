"""スクリーニング CLI の共通処理（引数、レート、下落の測定、再試行）。"""
import datetime
import itertools
import os
import sys
import urllib.error

import calendar_logic as cl
from jquants_client import CachingClient, JQuantsError

_CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".jq_cache")

# 各プランの上限（毎分 5 / 60 / 120 / 500 回）の約9割
_PLAN_RPS = {"free": 0.08, "light": 0.9, "standard": 1.8, "premium": 8.0}

EXIT_OK = 0
EXIT_ERROR = 1  # 再試行しても直らない
EXIT_RETRYABLE = 2  # レート制限やネットワークの失敗


def log(message):
    print(message, file=sys.stderr)


def add_common_arguments(parser):
    parser.add_argument("--window", type=int, default=10, help="基準日の後に最安値を探す営業日数（既定10）")
    parser.add_argument("--plan", choices=_PLAN_RPS, default="free",
                        help="契約プラン（既定: free）。プランごとに安全なレートを使う: "
                             + ", ".join(f"{plan}={rps}" for plan, rps in _PLAN_RPS.items()) + " req/sec")
    parser.add_argument("--max-rps", type=float,
                        help="APIリクエストの最大レート(req/sec)。--plan より優先（0はスロットル無効）")
    parser.add_argument("--no-cache", action="store_true", help="ディスクキャッシュを無効化する")
    parser.add_argument("--retry", action="store_true",
                        help="一時エラー(レート制限等/exit 2)のとき自動で待って再試行し、完走するまで繰り返す")
    parser.add_argument("--retry-wait", type=float, default=360.0, help="--retry 時の再試行間隔(秒)。既定360")


def validate_common_arguments(parser, args):
    if not 1 <= args.window <= 1000:
        parser.error("--window は1以上1000以下を指定してください")
    if args.retry_wait < 0:
        parser.error("--retry-wait は0以上を指定してください")
    if args.max_rps is not None and args.max_rps < 0:
        parser.error("--max-rps は0以上を指定してください（0はスロットル無効）")


def resolve_min_interval(plan, max_rps):
    rps = _PLAN_RPS[plan] if max_rps is None else max_rps
    return 1.0 / rps if rps > 0 else 0.0


def load_market_index(client, markets=None):
    """{code: (銘柄名, 市場)} を返す。markets を渡すと、その市場だけに絞る。"""
    index = {
        row["Code"]: (row.get("CoName", ""), row.get("MktNm", ""))
        for row in client.equities_master()
        if row.get("Code") and (markets is None or row.get("MktNm") in markets)
    }
    if not index:
        raise JQuantsError("市場マスタ(equities/master)が空です。プラン/契約でユニバースが取得できているか確認してください。")
    return index


def measure_drop(client, code, event_date, days_before, pad_days, window, threshold=1.0):
    """event_date の days_before 営業日前を基準日として下落を測り、(基準日, 結果) を返す。測れなければ None。"""
    bars = client.bars_daily(
        code,
        from_=(event_date - datetime.timedelta(days=pad_days)).strftime("%Y%m%d"),
        to=(event_date + datetime.timedelta(days=pad_days + window * 2)).strftime("%Y%m%d"),
    )
    if not bars:
        log(f"[warn] {code} 株価barsが空。スキップ")
        return None
    trading_days = [datetime.date.fromisoformat(bar["Date"]) for bar in bars]
    base_date = cl.trading_day_before(event_date, trading_days, days_before)
    if base_date is None:
        log(f"[warn] {code} {event_date}より前の取引日が不足。スキップ")
        return None
    result = cl.analyze_drop(bars, base_date, window=window, threshold=threshold)
    if result is None:
        log(f"[warn] {code} 基準日{base_date}またはその後の終値を取得不可。スキップ")
        return None
    if result.window_used < window:
        log(f"[warn] {code} 基準日以降の営業日が {result.window_used} 日のみ(window={window})。データ範囲端の可能性")
    return base_date, result


def drop_columns(result):
    return {
        "ref_close": result.ref_close,
        "min_close": result.min_close,
        "min_date": result.min_date.isoformat(),
        "drop_pct": round((1 - result.ratio) * 100, 2),
    }


def _run_once(args, client_class, screen):
    try:
        client = client_class(api_key=os.environ.get("JQUANTS_API_KEY", ""),
                              min_interval=resolve_min_interval(args.plan, args.max_rps))
        return screen(client if args.no_cache else CachingClient(client, _CACHE_DIR))
    except JQuantsError as e:
        log(f"[error] {e}")
        if "rate limit" not in str(e).lower():
            return EXIT_ERROR
        if args.no_cache:
            log("[hint] レート制限です。--no-cache のため再実行は最初からになります。"
                "--no-cache を外して --retry すると続きから再開できます（上位プランなら --plan light 等で高速化）。")
        else:
            log("[hint] レート制限です。--retry を付けるか、数分待って同じコマンドを再実行すれば、"
                "続きから再開します（上位プランなら --plan light 等で高速化）。")
        return EXIT_RETRYABLE
    except (urllib.error.URLError, TimeoutError) as e:
        log(f"[error] ネットワーク失敗(timeout等): {e}。時間をおいて再実行してください")
        return EXIT_RETRYABLE
    except (ValueError, KeyError, OverflowError) as e:
        log(f"[error] APIレスポンスの形式か日付の範囲が想定外です: {e}")
        return EXIT_ERROR


def execute(args, client_class, screen, sleep):
    """screen(client) を実行して終了コードを返す。--retry なら一時エラーの間は待って繰り返す。"""
    if not args.retry:
        return _run_once(args, client_class, screen)
    for attempt in itertools.count(1):
        log(f"[loop] 試行 {attempt} 回目...")
        code = _run_once(args, client_class, screen)
        if code != EXIT_RETRYABLE:
            log("[loop] 完了しました。" if code == EXIT_OK else "[loop] 恒久エラー(exit 1)。中止します。")
            return code
        log(f"[loop] 一時エラー(exit 2)。{args.retry_wait:.0f}秒待って再試行します。")
        sleep(args.retry_wait)
