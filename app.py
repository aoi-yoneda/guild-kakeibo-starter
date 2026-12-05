import os
from datetime import date

import streamlit as st

import constants as c
import guard
import holidays
import rates
import storage
import validation
from summary import in_month, months, summarize


# 回数はセッション（st.session_state）でなく、アプリ全体の入れ物に覚える。セッションで数えると、開き直すだけで 0 に戻る
# パスワードの失敗は接続元ごと（誰かが間違えても、ほかの人は入れる）。為替の呼び出しは相手の API を守るので、アプリ全体で 1 つ
@st.cache_resource
def limits():
    return {
        "login": guard.PerClient(c.LOGIN_FAIL_MAX, c.LOGIN_FAIL_WINDOW),
        "rates": guard.Limiter(c.RATE_CALL_MAX, c.RATE_CALL_WINDOW),
    }


# 同じ通貨・日付なら 1 時間は呼び直さない（失敗したときは覚えないので、次にまた呼ぶ）
@st.cache_data(ttl=3600, show_spinner=False)
def cached_rate(currency, day):
    # ここに来るのは覚えていないときだけ。外の API を実際に呼ぶ回数を数える
    if not limits()["rates"].hit():
        guard.log.warning("為替の呼び出しが上限（%d 回／時）に届いた", c.RATE_CALL_MAX)
        raise rates.RateError(c.MSG_RATE_LIMIT)
    return rates.fetch_rate(currency, day)


@st.cache_data(ttl=86400, show_spinner=False)
def cached_holidays(year):
    return holidays.fetch_holidays(year)


# 公開版（APP_MODE=demo）は、パスワードを入れた人だけが開ける。手元で起動するときは聞かない
if storage.DEMO and not st.session_state.get("signed_in"):
    password = os.environ.get("APP_PASSWORD", "")
    if not password:
        st.error(c.MSG_NO_PASSWORD)
        st.stop()
    client = guard.client_ip()
    fails = limits()["login"]
    if fails.full(client):
        st.error(c.MSG_LOCKED)
        st.stop()
    typed = st.text_input("パスワード", type="password")
    if not typed:
        st.stop()
    if not guard.password_ok(typed, password):
        fails.hit(client)
        guard.log.warning(
            "パスワードの失敗（接続元 %s・10 分で %d／%d 回）", client, fails.count(client), c.LOGIN_FAIL_MAX
        )
        st.error(c.MSG_WRONG_PASSWORD)
        st.stop()
    guard.log.info("パスワードで開いた（接続元 %s）", client)
    st.session_state["signed_in"] = True
    st.rerun()

# 見出しには全体の残高を出す。残高は収支を読んだあとで分かるので、場所だけ先に取っておく
heading = st.empty()
st.write(c.LEAD)
if storage.DEMO:
    st.warning(c.MSG_DEMO)

# kakeibo.db が無ければ作る（kakeibo.csv があれば、そのときだけ取り込む）
try:
    storage.init_db()
except storage.CsvImportError as e:
    st.error(c.MSG_CSV_BROKEN.format(error=e))
    st.stop()

with st.form("entry"):
    col1, col2 = st.columns(2)
    with col1:
        day = st.date_input("日付")
    with col2:
        kind = st.radio("区分", c.KINDS)
    col3, col4 = st.columns(2)
    with col3:
        amount = st.number_input("金額（円）", min_value=1, step=1)
    with col4:
        memo = st.text_input("メモ", max_chars=c.MEMO_MAX)
    category = st.selectbox("カテゴリ", c.CATEGORIES)
    submitted = st.form_submit_button("追加")

if submitted:
    errors = validation.entry_errors(kind, int(amount), memo)
    if errors:
        st.error(c.MSG_NOT_ADDED + "／".join(errors))
    else:
        storage.add_record(day.isoformat(), kind, int(amount), memo, category)

with st.expander("外貨の支出を入れる（円にして保存）"):
    with st.form("foreign"):
        col1, col2 = st.columns(2)
        with col1:
            f_day = st.date_input("日付", key="f_day")
        with col2:
            f_currency = st.selectbox("通貨", rates.CURRENCIES, key="f_currency")
        col3, col4 = st.columns(2)
        with col3:
            f_amount = st.number_input(
                "金額（外貨）", min_value=0.01, value=10.00, step=0.01, format="%.2f", key="f_amount"
            )
        with col4:
            f_memo = st.text_input("メモ", max_chars=c.MEMO_MAX, key="f_memo")
        f_category = st.selectbox("カテゴリ", c.CATEGORIES, key="f_category")
        f_submitted = st.form_submit_button("円にして追加")

if f_submitted:
    try:
        yen, f_note, rate_day = rates.convert(
            f_amount, f_currency, f_day.isoformat(), f_memo, fetch=cached_rate
        )
    except rates.RateError as e:
        st.error(c.MSG_RATE_FAILED.format(error=e))
    else:
        # 金額は 1 円から。0 円の行は「直す」の欄に入らない
        errors = validation.entry_errors("支出", yen, f_memo)
        if errors:
            st.error(f"{f_amount:.2f} {f_currency}（{yen} 円）は" + c.MSG_NOT_ADDED + "／".join(errors))
        else:
            storage.add_record(f_day.isoformat(), "支出", yen, f_note, f_category)
            st.success(f"{f_amount:.2f} {f_currency} を {yen:,} 円で追加しました（{rate_day} のレート）")

records = storage.load_records()

st.subheader("直す・消す")
if records:
    target = st.selectbox("直す行の id", [r["id"] for r in records], key="target")
    row = next(r for r in records if r["id"] == target)
    with st.form("edit"):
        new_day = st.date_input("日付", date.fromisoformat(row["日付"]), key=f"d{target}")
        new_kind = st.radio(
            "区分", c.KINDS, index=c.KINDS.index(row["区分"]), key=f"k{target}"
        )
        new_amount = st.number_input(
            "金額（円）", min_value=1, step=1, value=row["金額"], key=f"a{target}"
        )
        # 外貨の行は注記の分だけ 100 字を超えることがある。今のメモを切らずに直せる長さにする
        new_memo = st.text_input(
            "メモ", row["メモ"], max_chars=max(c.MEMO_MAX, len(row["メモ"])), key=f"m{target}"
        )
        cats = c.CATEGORIES
        new_category = st.selectbox(
            "カテゴリ", cats, index=cats.index(row["カテゴリ"]) if row["カテゴリ"] in cats else 0,
            key=f"c{target}",
        )
        col1, col2 = st.columns(2)
        save = col1.form_submit_button("直す")
        delete = col2.form_submit_button("消す")

    if save or delete:
        # 変える前に、同じ WHERE で何行に効くかを数える。1 行でなければ変えない
        hits = storage.count_by_id(target)
        if hits != 1:
            st.error(f"id {target} に当たる行が {hits} 件なので、変えませんでした")
        elif save:
            storage.update_record(
                target, new_day.isoformat(), new_kind, int(new_amount), new_memo, new_category
            )
            st.success(f"id {target} の 1 行を直しました")
        else:
            storage.delete_record(target)
            st.success(f"id {target} の 1 行を消しました")
        records = storage.load_records()
else:
    st.caption(c.MSG_NO_RECORDS)

heading.title(f"{c.TITLE}（残高 {summarize(records)[2]:,} 円）")

# 月で絞ると、合計と一覧の両方がその月だけになる
month = st.selectbox("月", ["すべて"] + months(records), key="month")
shown = records if month == "すべて" else in_month(records, month)
income, expense, balance = summarize(shown)

col1, col2, col3 = st.columns(3)
col1.metric("収入", f"{income:,} 円")
col2.metric("支出", f"{expense:,} 円")
col3.metric("残高", f"{balance:,} 円")

# 一覧の日付に祝日の印を付ける。取れなくても一覧は出す
# 取れなかった年は覚えておき、操作のたびに呼び直さない（起動し直すと、もう一度試す）
failed_years = st.session_state.setdefault("holiday_failed_years", {})
today = date.today()
years = sorted({int(r["日付"][:4]) for r in records} | {today.year})
holiday_names = {}
got_this_year = False
for year in years:
    if year in failed_years:
        continue
    try:
        holiday_names.update(cached_holidays(year))
        got_this_year = got_this_year or year == today.year
    except holidays.HolidayError as e:
        failed_years[year] = str(e)

st.subheader("一覧")
if failed_years:
    st.warning(c.MSG_HOLIDAY_FAILED + "／".join(failed_years.values()))
if got_this_year:
    this_month = holidays.in_month(holiday_names, today.year, today.month)
    if this_month:
        st.caption(
            "今月の祝日: " + "、".join(f"{d[5:]} {name}" for d, name in sorted(this_month.items()))
        )
    else:
        st.caption("今月の祝日: なし")
st.dataframe([dict(r, 祝日=holidays.mark(r["日付"], holiday_names)) for r in shown])
