"""配当権利落ち後の下落銘柄スクリーニング(J-Quants V2完結, 標準ライブラリのみ)。"""
import argparse
import csv
import datetime
import re
import time

import calendar_logic as cl
import screening
from jquants_client import JQuantsClient, JQuantsError
from screening import log

TARGET_MARKETS = ("プライム", "スタンダード")


def _scan_summaries(client, target_month):
    dates = cl.disclosure_dates(target_month)
    rows = []
    for i, date in enumerate(dates, 1):
        log(f"[info] 開示日スキャン {i}/{len(dates)}: {date}")
        try:
            rows.extend(client.fins_summary(date=date))
        except JQuantsError as e:
            if "subscription covers" not in str(e):
                raise
            # 日付は昇順なので、以降もすべて提供範囲外になる
            log(f"[warn] {date} はデータ提供範囲外です。スキャンを打ち切り、取得済み分で続行します。"
                f"（対象月 {target_month} が新しすぎる可能性。範囲内の古い月、例 --month 2025-12 を試してください）")
            break
    return rows


def run(client, target_month, threshold, window, limit=None):
    """該当銘柄の dict のリストを返す。limit は処理する候補数の上限。"""
    events = [e for e in cl.dividend_events(_scan_summaries(client, target_month))
              if f"{e.record_date:%Y-%m}" == target_month][:limit]
    hits = []
    if events:
        market_index = screening.load_market_index(client, TARGET_MARKETS)
    else:
        log(f"[info] {target_month} に該当する配当イベントが見つかりませんでした。")

    for i, (code, record_date) in enumerate(events, 1):
        log(f"[info] 候補 {i}/{len(events)}: {code} 権利確定{record_date}")
        if code not in market_index:
            continue
        # 権利付最終日は基準日の2営業日前
        measured = screening.measure_drop(client, code, record_date, days_before=2, pad_days=20,
                                          window=window, threshold=threshold)
        if measured is None or not measured[1].hit:
            continue
        kijitsu, result = measured
        name, market = market_index[code]
        hits.append({"code": code, "name": name, "market": market, "kijitsu": kijitsu.isoformat(),
                     **screening.drop_columns(result)})

    log(f"=== {target_month} 権利確定・指定日終値の{threshold * 100:.0f}%未満まで下落した銘柄 ===")
    if not hits:
        log("該当銘柄はありませんでした。")
    for h in hits:
        print(f"{h['code']} {h['name']} ({h['market']}) 指定日{h['kijitsu']} "
              f"終値{h['ref_close']}→最安{h['min_close']}({h['min_date']}) 下落{h['drop_pct']}%")
    return hits


def write_csv(path, hits):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["コード", "銘柄名", "市場", "指定日"])
        writer.writerows([h["code"], h["name"], h["market"], h["kijitsu"]] for h in hits)


def main(argv=None, sleep=time.sleep):
    parser = argparse.ArgumentParser(description="配当権利落ち後の下落銘柄スクリーニング")
    parser.add_argument("--month", help="対象の権利確定月 YYYY-MM(未指定なら約4ヶ月前)")
    parser.add_argument("--threshold", type=float, default=0.95)
    parser.add_argument("--csv", help="該当銘柄をCSV出力（コード/銘柄名/市場/指定日）")
    parser.add_argument("--limit", type=int,
                        help="候補barsの処理数を制限（開示日スキャンのコール数は減らない）")
    screening.add_common_arguments(parser)
    args = parser.parse_args(argv)
    screening.validate_common_arguments(parser, args)
    if not 0 < args.threshold <= 1:
        parser.error("--threshold は 0 より大きく 1 以下の値を指定してください")
    if args.limit is not None and args.limit < 1:
        parser.error("--limit は1以上を指定してください")
    if args.month is not None and not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", args.month):
        parser.error("--month は YYYY-MM 形式（月は01〜12）で指定してください")

    target_month = args.month or cl.default_target_month(datetime.date.today())
    log(f"[info] 対象月: {target_month} / プラン: {args.plan} / "
        f"リクエスト間隔: {screening.resolve_min_interval(args.plan, args.max_rps):.3f}s")

    def screen(client):
        hits = run(client, target_month, args.threshold, args.window, limit=args.limit)
        if args.csv:
            try:
                write_csv(args.csv, hits)
            except OSError as e:
                log(f"[error] CSV出力失敗: {e}")
                return screening.EXIT_ERROR
            log(f"[info] 該当銘柄を {args.csv} に出力しました")
        return screening.EXIT_OK

    return screening.execute(args, JQuantsClient, screen, sleep)


if __name__ == "__main__":
    raise SystemExit(main())
