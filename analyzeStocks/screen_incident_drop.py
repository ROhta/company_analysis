"""公表イベント（サイバー攻撃・情報漏洩等）後の下落スクリーニング(J-Quants V2完結, 標準ライブラリのみ)。

入力CSVの公表イベントごとに、公表直前営業日の終値からその後の最安値までの下落率を求め、
下落幅の大きい順に Markdown 表で標準出力へ出す。
"""
import argparse
import csv
import datetime
import io
import time
import typing

import screening
from jquants_client import JQuantsClient
from screening import log


class Incident(typing.NamedTuple):
    code: str
    announce_date: datetime.date
    name: str = ""


def parse_incidents(csv_text):
    """CSV（列: code,announce_date[,name]）を、重複を除いて入力順の Incident のリストにする。"""
    reader = csv.DictReader(io.StringIO(csv_text))
    if reader.fieldnames is None:
        raise ValueError("CSVにヘッダ行がありません")
    fields = {f.strip() for f in reader.fieldnames if f}
    if not {"code", "announce_date"} <= fields:
        raise ValueError(f"CSVには code と announce_date の列が必要です（実際: {','.join(sorted(fields))}）")
    incidents = {}
    for lineno, row in enumerate(reader, start=2):
        code, raw_date, name = ((row.get(key) or "").strip() for key in ("code", "announce_date", "name"))
        if not code and not raw_date:
            continue
        if not code or not raw_date:
            raise ValueError(f"{lineno}行目: code と announce_date の両方を指定してください")
        try:
            announce_date = datetime.date.fromisoformat(raw_date)
        except ValueError:
            raise ValueError(f"{lineno}行目: announce_date の形式が不正です: {raw_date!r}")
        incidents.setdefault((normalize_code(code), announce_date), Incident(code, announce_date, name))
    if not incidents:
        raise ValueError("CSVに有効な事例がありません")
    return list(incidents.values())


def normalize_code(code):
    """4桁コードを J-Quants の5桁形式（末尾0）にする。"""
    code = code.strip()
    return code + "0" if len(code) == 4 else code


def run(client, incidents, window):
    """下落率の大きい順に並べた結果 dict のリストを返す。"""
    market_index = screening.load_market_index(client)
    results = []
    for i, incident in enumerate(incidents, 1):
        log(f"[info] 事例 {i}/{len(incidents)}: {incident.code} 公表{incident.announce_date}")
        api_code = normalize_code(incident.code)
        # 引け後の公表かどうかは分からないため、一律に公表の前営業日を基準にする
        measured = screening.measure_drop(client, api_code, incident.announce_date, days_before=1,
                                          pad_days=45, window=window)
        if measured is None:
            continue
        anchor, result = measured
        name, market = market_index.get(api_code, (incident.name, ""))
        results.append({"code": incident.code, "name": name, "market": market,
                        "announce_date": incident.announce_date.isoformat(), "anchor_date": anchor.isoformat(),
                        **screening.drop_columns(result)})
    return sorted(results, key=lambda r: r["drop_pct"], reverse=True)


def format_results_markdown(results, window):
    lines = [f"## 公表後の下落率ランキング（基準：公表直前営業日の終値 → 以後{window}営業日以内の最安値）", ""]
    if not results:
        return "\n".join([*lines, "該当する結果はありませんでした（株価データを取得できた事例がありません）。"])
    return "\n".join([
        *lines,
        "| 順位 | コード | 銘柄名 | 市場 | 公表日 | 基準日 | 基準終値 | 最安値 | 最安日 | 下落率 |",
        "|---:|---|---|---|---|---|---:|---:|---|---:|",
        *(f"| {rank} | {r['code']} | {r['name']} | {r['market']} | {r['announce_date']} | {r['anchor_date']} "
          f"| {r['ref_close']:,.1f} | {r['min_close']:,.1f} | {r['min_date']} | {r['drop_pct']:.2f}% |"
          for rank, r in enumerate(results, 1)),
        "",
        "※ 終値は調整前の生値（V2の `C`）で比較。株式分割・併合をまたぐ場合は実勢とずれることがあります。",
    ])


def main(argv=None, sleep=time.sleep):
    parser = argparse.ArgumentParser(description="公表イベント後の下落スクリーニング")
    parser.add_argument("--input", required=True, help="事例CSVのパス（列: code,announce_date[,name]）")
    screening.add_common_arguments(parser)
    args = parser.parse_args(argv)
    screening.validate_common_arguments(parser, args)

    try:
        with open(args.input, encoding="utf-8-sig") as f:
            incidents = parse_incidents(f.read())
    except (OSError, ValueError) as e:
        log(f"[error] 入力CSVを読めません: {e}")
        return screening.EXIT_ERROR
    log(f"[info] 事例 {len(incidents)} 件 / window={args.window}営業日 / プラン: {args.plan}")

    def screen(client):
        print(format_results_markdown(run(client, incidents, args.window), args.window))
        return screening.EXIT_OK

    return screening.execute(args, JQuantsClient, screen, sleep)


if __name__ == "__main__":
    raise SystemExit(main())
