import storage

KINDS = ["収入", "支出"]


def entry_errors(kind, amount, memo):
    """追加する前に確かめる。直してほしいことを文のリストで返す（空のリストなら入れてよい）

    画面の入力欄でも決まりを付けているが、外貨の円換算のように画面を通らない値もあるので、ここで見る
    """
    errors = []
    if kind not in KINDS:
        errors.append("区分は「収入」か「支出」にしてください")
    if isinstance(amount, bool) or not isinstance(amount, int):
        errors.append("金額は整数（円）で入れてください")
    elif amount < 1:
        errors.append("金額が 1 円より少ないです")
    if len(memo) > storage.MEMO_MAX:
        errors.append(f"メモは {storage.MEMO_MAX} 字までです")
    return errors
