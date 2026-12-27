"""配当権利落ちスクリーニングの純粋ロジック（ネットワーク非依存）。"""
import calendar
import datetime
import typing

_DIVIDEND_COLUMNS = {"FYFinancialStatements": "DivFY", "2QFinancialStatements": "Div2Q"}


def _to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class DividendEvent(typing.NamedTuple):
    code: str
    record_date: datetime.date


def dividend_events(summary_rows):
    """決算サマリ行から、配当のある権利確定イベントを重複なく record_date 順で返す。"""
    events = {
        DividendEvent(row["Code"], datetime.date.fromisoformat(row["CurPerEn"]))
        for row in summary_rows
        for doc_type, column in _DIVIDEND_COLUMNS.items()
        if str(row.get("DocType", "")).startswith(doc_type)
        and (_to_float(row.get(column)) or 0) > 0
        and row.get("Code") and row.get("CurPerEn")
    }
    return sorted(events, key=lambda e: (e.record_date, e.code))


def trading_day_before(date, trading_days, count):
    """date より前で count 番目に近い取引日を返す。足りなければ None。"""
    before = sorted(d for d in trading_days if d < date)
    return before[-count] if len(before) >= count else None


class AnalysisResult(typing.NamedTuple):
    ref_close: float
    min_close: float
    min_date: datetime.date
    ratio: float
    hit: bool
    window_used: int  # 基準日より後に存在した取引日数（終値の欠損を含む）


def analyze_drop(price_rows, base_date, window, threshold):
    """基準日の終値と、その後 window 営業日の最安値を比べる。終値が足りなければ None。"""
    prices = sorted(((datetime.date.fromisoformat(row["Date"]), _to_float(row.get("C"))) for row in price_rows),
                    key=lambda price: price[0])
    index = next((i for i, (date, _) in enumerate(prices) if date == base_date), None)
    if index is None:
        return None
    ref_close = prices[index][1]
    after = prices[index + 1: index + 1 + window]
    closes = [(close, date) for date, close in after if close is not None]
    if ref_close is None or ref_close <= 0 or not closes:
        return None
    min_close, min_date = min(closes)
    return AnalysisResult(
        ref_close=ref_close,
        min_close=min_close,
        min_date=min_date,
        ratio=min_close / ref_close,
        hit=min_close < threshold * ref_close,
        window_used=len(after),
    )


def default_target_month(today):
    """データ提供の遅延を見越し、4ヶ月前の年月 'YYYY-MM' を返す。"""
    year, month = divmod(today.year * 12 + today.month - 1 - 4, 12)
    return f"{year:04d}-{month + 1:02d}"


def disclosure_dates(year_month):
    """対象月末から60日間の平日を返す（決算短信は原則、期末後45日以内に開示される）。"""
    year, month = map(int, year_month.split("-"))
    month_end = datetime.date(year, month, calendar.monthrange(year, month)[1])
    days = (month_end + datetime.timedelta(days=n) for n in range(61))
    return [day.isoformat() for day in days if day.weekday() < 5]
