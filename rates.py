from decimal import ROUND_HALF_UP, Decimal

import requests

# Frankfurter（キー不要・無料の為替 API）。providers=ECB で欧州中央銀行の参考レートに絞る
URL = "https://api.frankfurter.dev/v2/rates"
CURRENCIES = ["USD", "EUR", "GBP", "KRW"]
TIMEOUT = 5


class RateError(Exception):
    """レートを取れなかったとき。画面では理由を出し、円で入れてもらう"""


def fetch_rate(currency, day):
    """1 currency が何円かを返す。返り値は (レート, レートの日付)

    土日・休みの日を頼むと、その前の営業日のレートが返る（日付も前の営業日になる）
    """
    params = {"base": currency, "quotes": "JPY", "date": day, "providers": "ECB"}
    try:
        res = requests.get(URL, params=params, timeout=TIMEOUT)
    except requests.RequestException as e:
        raise RateError(f"為替の API につながりませんでした（{type(e).__name__}）") from e
    if res.status_code != 200:
        raise RateError(f"レートを取れませんでした（{res.status_code}）")
    try:
        data = res.json()
    except ValueError as e:
        raise RateError("レートの返事が JSON ではありませんでした") from e
    # 成功すると [{"date": ..., "base": ..., "quote": "JPY", "rate": ...}] のリスト
    if not data:
        raise RateError(f"{day} の {currency} のレートがありませんでした")
    # 思っていた形でない返事（リストでない・rate が無い・数でない）も、画面を止めずに円で入れてもらう
    try:
        rate = float(data[0]["rate"])
        rate_day = data[0]["date"]
    except (KeyError, IndexError, TypeError, ValueError) as e:
        raise RateError("レートの返事が、思っていた形ではありませんでした") from e
    return rate, rate_day


def convert(amount, currency, day, memo="", fetch=fetch_rate):
    """外貨の支出を円にする。返り値は (円, 保存するメモ, レートの日付)

    レートは fetch で取る。画面からは 1 時間覚えておく版を渡す。テストでは偽物を渡せる
    """
    rate, rate_day = fetch(currency, day)
    yen = to_yen(amount, rate)
    note = f"{amount:.2f} {currency}・{rate_day} のレート {rate}"
    return yen, f"{memo}（{note}）" if memo else note, rate_day


def to_yen(amount, rate):
    """外貨の金額を円にする。1 円未満は四捨五入（0.5 円は切り上げ）

    round() は 0.5 をいちばん近い偶数に寄せる（232.5 → 232）ので使わない
    """
    yen = Decimal(str(amount)) * Decimal(str(rate))
    return int(yen.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
