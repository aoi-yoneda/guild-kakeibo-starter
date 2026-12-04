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
