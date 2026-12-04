import storage
from validation import entry_errors


# 条件: 金額は 1 円以上の整数
def test_ok_entry_has_no_errors():
    assert entry_errors("支出", 1200, "ランチ") == []


def test_one_yen_is_ok():
    assert entry_errors("支出", 1, "") == []


def test_zero_yen_is_ng():
    assert entry_errors("支出", 0, "ガム") == ["金額が 1 円より少ないです"]


def test_amount_must_be_integer():
    assert entry_errors("支出", 12.5, "本") == ["金額は整数（円）で入れてください"]


# 区分は「収入」か「支出」だけ
def test_unknown_kind_is_ng():
    assert entry_errors("貯金", 1000, "") == ["区分は「収入」か「支出」にしてください"]


# メモは 100 字まで
def test_memo_up_to_100_is_ok():
    assert entry_errors("支出", 500, "あ" * storage.MEMO_MAX) == []


def test_memo_over_100_is_ng():
    assert entry_errors("支出", 500, "あ" * 101) == ["メモは 100 字までです"]


def test_all_errors_are_listed_at_once():
    assert len(entry_errors("貯金", 0, "あ" * 101)) == 3
