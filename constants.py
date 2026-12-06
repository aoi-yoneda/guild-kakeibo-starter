# 画面に出す文言と選択肢。変えるときはここだけ直す（SPEC.md と README も合わせる）

TITLE = "うちの家計簿"
LEAD = "収支を入れて、一覧と合計で見るアプリです"

KINDS = ["収入", "支出"]
CATEGORIES = ["未分類", "食費", "日用品", "交通", "住まい", "給料", "その他"]
# 入力欄で打てるメモの長さ。外貨の行は、このあとに元の金額とレートの注記が付く
MEMO_MAX = 100

MSG_CSV_BROKEN = "{error}。kakeibo.csv の列（日付,区分,金額,メモ）と金額を直してから、起動し直してください"
MSG_NOT_ADDED = "入れませんでした: "
MSG_RATE_FAILED = "{error}。上の欄に円で入れてください"
MSG_HOLIDAY_FAILED = "祝日の印を付けられませんでした: "
MSG_NO_RECORDS = "まだ収支がありません"

# 公開版（APP_MODE=demo）
MSG_DEMO = "公開用のデモです。入っているのは作り物の見本だけで、止めると消えます。本物の収支は入れないでください"
MSG_NO_PASSWORD = "公開版は、APP_PASSWORD を渡したときだけ開きます"
MSG_WRONG_PASSWORD = "パスワードが違います"
MSG_LOCKED = "この接続元からのパスワードの失敗が続いたので、しばらく開けません。時間をおいてください"

# 上限（数はメモリにだけあり、タスクが入れ替わると 0 に戻る）
LOGIN_FAIL_MAX = 5  # パスワードの失敗は、接続元（IP）ごとに 10 分に 5 回まで
LOGIN_FAIL_WINDOW = 600
RATE_CALL_MAX = 30  # 為替の API を実際に呼ぶのは、アプリ全体で 1 時間に 30 回まで（覚えたレートを使うときは数えない）
RATE_CALL_WINDOW = 3600
MSG_RATE_LIMIT = "為替の API を呼ぶ回数が 1 時間の上限に届きました"
