# 受け入れのメモ（v0.2.0 の前）

品質とリファクタのトラックで直した家計簿を、出してよいかを決めたメモ。

## 判断

受け入れる。残っている問題は「後回し」に書いたもので、どれもお金の数を間違えない。

## 条件①〜⑤と証拠

| 条件 | 結果 | 証拠 |
| --- | --- | --- |
| ① 追加すると一覧に出る | OK | checklist.md の ①・tests/test_app.py |
| ② 金額は 1 円以上の整数 | OK | checklist.md の ②・tests/test_validation.py |
| ③ 残高は収入 − 支出 | OK | checklist.md の ③・tests/test_summary.py |
| ④ 閉じても残る | OK | checklist.md の ④・tests/test_app.py |
| ⑤ 外貨は円換算（四捨五入・為替が取れなくても止まらない） | OK | checklist.md の ⑤・tests/test_rates.py |

## 対象外

- ログイン、ほかの人との共有、銀行口座やカードとのつなぎこみ（SPEC の「やらないこと」）

## 説明（SPEC と合っている）

- SPEC.md・README・AGENTS.md は品質のダンジョン 2・3 で今のコードに合わせた。SPEC にあって作っていない機能は無い

## 秘密

- kakeibo.db・kakeibo.csv・.env は .gitignore に入れて、上げていない。README と .env.example には設定の名前と意味だけを書いた

## 確かめたこと

- 確認表（checklist.md）を全部の行で通し直した。NG だった 0.5 円の四捨五入は OK になった
- `python -m pytest` が全部通る（ネットに出ない。為替の通信は偽物に差し替えて、成功・タイムアウト・見つからない・JSON でない・思っていた形でない返事を見た）
- 品質のチェックリストで自己評価した（下）
- わざと壊して、テストが落ちるかを見た（validation.py の amount < 1 を amount < 0 にする → AI が書いた真ん中の値だけのテストは通り、0 円のテストが落ちる／to_yen を round() に戻す → test_to_yen_rounds_half_up が落ちる／fetch_rate の try を外す → 思っていた形でない返事のテストが落ちる）

## 品質のチェックリスト

| 観点 | 結果 | メモ |
| --- | --- | --- |
| 受け入れ条件ごとに確かめ方がある | OK | checklist.md |
| 入力チェックがテストされている | OK | tests/test_validation.py |
| 外の API が止まっても画面が止まらない | OK | 為替は円の欄から入れられる。祝日は印なしで続く |
| 外の API の返事の形が違っても止まらない | OK | このダンジョンで足した |
| README だけで起動できる | OK | 品質のダンジョン 3 |
| SPEC とコードが合っている | OK | 品質のダンジョン 2 |
| 秘密・実データが上がっていない | OK | kakeibo.db・kakeibo.csv・.env は .gitignore |

## 後回し（Issue にした）

- 外貨の行を「直す・消す」で金額を変えても、メモの元の金額とレートは変わらない
- 祝日の API の返事の形が違うときのテストが、まだ少ない
