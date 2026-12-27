"""J-Quants API V2 の薄いクライアント(標準ライブラリのみ)。"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://api.jquants.com/v2"
DEFAULT_TIMEOUT = 30


class JQuantsError(RuntimeError):
    pass


def _default_fetch(url, headers):
    """HTTPError でも投げずに (status_code, body_text) を返す。"""
    req = urllib.request.Request(url, headers=headers)
    try:
        # url のホストは BASE_URL 固定で、外部から変えられるのはクエリ値だけなので SSRF に当たらない
        with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT) as resp:  # nosemgrep
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


class JQuantsClient:
    def __init__(self, api_key, fetch=_default_fetch, max_retries=5, sleep=time.sleep,
                 min_interval=0.34):
        if not api_key:
            raise JQuantsError("JQUANTS_API_KEY が設定されていません")
        if max_retries < 1:
            raise JQuantsError("max_retries は1以上である必要があります")
        if min_interval < 0:
            raise JQuantsError("min_interval は0以上である必要があります")
        self._api_key = api_key
        self._fetch = fetch
        self._max_retries = max_retries
        self._sleep = sleep
        self._min_interval = min_interval

    def _request_with_retry(self, url):
        if self._min_interval:
            self._sleep(self._min_interval)
        for attempt in range(self._max_retries):
            if attempt:
                self._sleep(min(2 ** (attempt - 1), 30))
            status, body = self._fetch(url, {"x-api-key": self._api_key})
            if status != 429:
                break
        return status, body

    def _get(self, path, **params):
        query = {key: value for key, value in params.items() if value}
        results = []
        while True:
            status, body = self._request_with_retry(f"{BASE_URL}{path}?{urllib.parse.urlencode(query)}")
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                raise JQuantsError(f"HTTP {status}: (non-JSON body) {body[:200]}")
            if status != 200:
                raise JQuantsError(payload.get("message", f"HTTP {status}: {body}"))
            results.extend(payload.get("data", []))
            if not payload.get("pagination_key"):
                return results
            query["pagination_key"] = payload["pagination_key"]

    def fins_summary(self, date=None, code=None):
        return self._get("/fins/summary", code=code, date=date)

    def equities_master(self, code=None):
        return self._get("/equities/master", code=code)

    def bars_daily(self, code, date=None, from_=None, to=None):
        return self._get("/equities/bars/daily", code=code, date=date, to=to, **{"from": from_})


class CachingClient:
    """再実行時に続きから再開できるよう、日付つきの応答をディスクに残すラッパー。"""

    def __init__(self, inner, cache_dir):
        self._inner = inner
        self._cache_dir = cache_dir

    def _cached(self, kind, key, fetch):
        path = os.path.join(self._cache_dir, kind, f"{key}.json")
        try:
            with open(path, encoding="utf-8") as f:
                cached = json.load(f)
            if cached is not None:
                return cached
        except (json.JSONDecodeError, OSError):
            pass  # 無い、または壊れたキャッシュは取り直す

        result = fetch()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        # 書き込みの途中で止まっても、壊れたファイルを正規のパスに残さない
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
        os.replace(tmp, path)
        return result

    def fins_summary(self, date=None, **kwargs):
        if date is None:
            return self._inner.fins_summary(**kwargs)
        return self._cached("summary", date, lambda: self._inner.fins_summary(date=date, **kwargs))

    def equities_master(self, **kwargs):
        """新規上場を拾うため、キャッシュしない。"""
        return self._inner.equities_master(**kwargs)

    def bars_daily(self, code, from_=None, to=None, **kwargs):
        return self._cached("bars", f"{code}_{from_ or ''}_{to or ''}",
                            lambda: self._inner.bars_daily(code, from_=from_, to=to, **kwargs))
