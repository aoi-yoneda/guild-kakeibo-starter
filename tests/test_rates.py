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
