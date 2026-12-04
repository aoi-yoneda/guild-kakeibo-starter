import pytest

import rates


# 条件: 外貨は円換算（1 円未満は四捨五入）
def test_to_yen_rounds_half_up():
    # 1.50 USD × 155.0 = 232.5 円。round() だと 232 になっていた（確認表の NG）
    assert rates.to_yen(1.5, 155.0) == 233


def test_to_yen_rounds_down_below_half():
    # 155.4 円は切り捨てて 155 円
    assert rates.to_yen(1.0, 155.4) == 155


def test_to_yen_can_be_zero_for_small_amounts():
    # 0 円になる金額は、画面で「1 円より少ない」と止める
    assert rates.to_yen(3, 0.1047) == 0


# 円換算の段取り（rates.convert）。レートは偽物の fetch で渡し、ネットに出ない
def test_convert_returns_yen_and_memo_with_rate():
    def fake_fetch(currency, day):
        return 155.12, "2026-11-20"

    yen, memo, rate_day = rates.convert(12.5, "USD", "2026-11-22", "本", fetch=fake_fetch)
    assert yen == 1939
    assert memo == "本（12.50 USD・2026-11-20 のレート 155.12）"
    assert rate_day == "2026-11-20"


def test_convert_without_memo_keeps_only_the_note():
    _, memo, _ = rates.convert(3, "EUR", "2026-11-20", fetch=lambda c, d: (170.5, d))
    assert memo == "3.00 EUR・2026-11-20 のレート 170.5"


# 為替の通信を偽物に差し替える。conftest で requests.get は塞いであるので、テストごとに上書きする
class FakeResponse:
    def __init__(self, status_code=200, data=None, not_json=False):
        self.status_code = status_code
        self._data = data
        self._not_json = not_json

    def json(self):
        if self._not_json:
            raise ValueError("not json")
        return self._data


def fake_get(monkeypatch, response=None, error=None):
    calls = []

    def get(url, params=None, timeout=None):
        calls.append({"url": url, "params": params, "timeout": timeout})
        if error:
            raise error
        return response

    monkeypatch.setattr(rates.requests, "get", get)
    return calls


def test_fetch_rate_success(monkeypatch):
    calls = fake_get(
        monkeypatch,
        FakeResponse(data=[{"date": "2026-11-20", "base": "USD", "quote": "JPY", "rate": 155.12}]),
    )
    assert rates.fetch_rate("USD", "2026-11-22") == (155.12, "2026-11-20")
    assert calls[0]["params"]["base"] == "USD"
    assert calls[0]["params"]["date"] == "2026-11-22"
    assert calls[0]["timeout"] == rates.TIMEOUT


def test_fetch_rate_timeout_becomes_rate_error(monkeypatch):
    fake_get(monkeypatch, error=rates.requests.Timeout("too slow"))
    with pytest.raises(rates.RateError, match="つながりませんでした（Timeout）"):
        rates.fetch_rate("USD", "2026-11-20")


def test_fetch_rate_not_found_becomes_rate_error(monkeypatch):
    fake_get(monkeypatch, FakeResponse(status_code=404))
    with pytest.raises(rates.RateError, match="404"):
        rates.fetch_rate("XYZ", "2026-11-20")


def test_fetch_rate_not_json_becomes_rate_error(monkeypatch):
    fake_get(monkeypatch, FakeResponse(not_json=True))
    with pytest.raises(rates.RateError, match="JSON ではありません"):
        rates.fetch_rate("USD", "2026-11-20")


def test_fetch_rate_empty_list_becomes_rate_error(monkeypatch):
    fake_get(monkeypatch, FakeResponse(data=[]))
    with pytest.raises(rates.RateError, match="レートがありませんでした"):
        rates.fetch_rate("USD", "2026-11-20")


@pytest.mark.parametrize(
    "data",
    [
        [{"date": "2026-11-20", "base": "USD", "quote": "JPY"}],  # rate が無い
        {"rates": {"JPY": 155.12}},  # リストでない（古い形）
        [{"date": "2026-11-20", "rate": "abc"}],  # rate が数でない
    ],
)
def test_fetch_rate_unexpected_json_becomes_rate_error(monkeypatch, data):
    fake_get(monkeypatch, FakeResponse(data=data))
    with pytest.raises(rates.RateError, match="思っていた形ではありませんでした"):
        rates.fetch_rate("USD", "2026-11-20")
