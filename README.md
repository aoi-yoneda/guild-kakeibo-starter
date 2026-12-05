# 家計簿

収支を入れて、一覧と合計で見る Streamlit のアプリです。

## 起動

要るもの: Python 3.10 以上（ギルドの教材では 3.12 を入れます）と Git。為替と祝日を取るのにネットを使います（登録・キーは要りません）。
まだ手元に無ければ、好きなフォルダで clone してから、下の手順に進みます（自分の GitHub の家計簿なら、URL を自分のリポジトリにします）。

```bash
git clone https://github.com/aoi-yoneda/guild-kakeibo-starter.git kakeibo
cd kakeibo
```

Windows（PowerShell）:

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Mac（ターミナル）:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

ブラウザで http://localhost:8501 が開き、「うちの家計簿」の画面が出ます。止めるときはターミナルで Ctrl + C。
2 回目からは、フォルダを開いて `.venv` を有効にし（Windows は `.venv\Scripts\activate`、Mac は `source .venv/bin/activate`）、`streamlit run app.py` だけで起動します。

## 設定

設定は環境変数で渡します。今あるのは次の 3 つで、渡さなければ決まった値で動きます。名前と意味は .env.example にもあります（値は書いていません）。

| 環境変数 | 意味 | 渡さないとき |
| --- | --- | --- |
| `KAKEIBO_DB_PATH` | 収支を残す SQLite のファイルの場所 | app.py と同じフォルダの kakeibo.db |
| `APP_MODE` | `demo` にすると公開版（下の「公開版（デモ）」） | 手元で使うふつうの家計簿 |
| `APP_PASSWORD` | 公開版を開くパスワード。手元で試す用と公開用は別にする | 公開版は開かない |

渡すときは、起動する前に同じターミナルで打ちます（そのターミナルを閉じると消えます）。

```powershell
$env:KAKEIBO_DB_PATH = "D:\kakeibo-data\kakeibo.db"   # Windows
```

```bash
export KAKEIBO_DB_PATH="$HOME/kakeibo-data/kakeibo.db"   # Mac
```

フォルダは先に作っておきます（ファイルは無ければ起動したときに作ります）。.env というファイルに書いても、このアプリは読みません。.env は .gitignore に入れています。

## Docker で起動

Docker Desktop があれば、Python を入れなくても起動できます。フォルダで次の 1 行を打ち、ブラウザで http://localhost:8501 を開きます。止めるときは `docker compose down` です。

```bash
docker compose up -d
```

イメージの作り方は Dockerfile、起動の設定は compose.yaml にあります。コンテナの中では `KAKEIBO_DB_PATH` を /data/kakeibo.db にして、収支を volume（kakeibo-data）に残します。`docker compose down` で止めても収支は残り、`docker compose down -v` で volume ごと消すと収支も消えます。
kakeibo.db・kakeibo.csv・.env は .dockerignore に書いて、イメージに入れていません。コンテナの家計簿は、手元の kakeibo.db とは別の空の表から始まります。

## AWS の許可

AWS に出すときの IAM ユーザーには、AWS の管理ポリシー（AmazonEC2ContainerRegistryPowerUser・AmazonECS_FullAccess・CloudWatchLogsReadOnlyAccess・SignInLocalDevelopmentAccess）に入っていない操作だけを、インラインポリシーで足します。例は deploy/iam-kakeibo-deploy.json です（アカウント ID は 123456789012 のダミー。自分の ID に直して使います）。
ECR の倉庫の作成と削除、タスク実行ロール（ecsTaskExecutionRole）の作成とその許可、Parameter Store の /kakeibo/ の下、ロググループ /ecs/kakeibo とセキュリティグループの削除で、どれも kakeibo に絞っています。絞れないのは、パラメータの一覧（ssm:DescribeParameters）と、ID が作るまで決まらないセキュリティグループ（東京リージョンまで）です。

## 公開版（デモ）

`APP_MODE=demo` で起動すると、人に見せるための公開版になります。

- 入っているのは sample.csv の作り物の 3 行だけです。kakeibo.db・kakeibo.csv・`KAKEIBO_DB_PATH` は読みません
- 収支はコンテナの中の一時フォルダに置くので、止めると消えます（AWS の ECS でタスクを止めたときも同じです）。本物の収支は入れません
- `APP_PASSWORD` を入れた人だけが開けます。`APP_PASSWORD` を渡さないと開きません
- パスワードの失敗は、接続元（IP）ごとに 10 分に 5 回まで。届くと、その接続元はしばらく入れません。ほかの接続元は入れます。開き直しても（新しいセッションでも）数は 0 に戻りません
- 接続元の IP は、通信の相手の IP をそのまま使います。ECS ではロードバランサーを置かずに直接つなぐ前提なので、X-Forwarded-For などのヘッダーは見ません（書き換えられるため）。同じ Wi-Fi や会社のネットからの人は、同じ接続元に数えられます
- 為替の API を実際に呼ぶのは、アプリ全体で 1 時間に 30 回まで（覚えているレートを使うときは数えません）。守るのは相手の API なので、人ごとでなく全体で数えます。届くと、円の欄から入れてもらいます
- 失敗の回数と呼び出しの回数はメモリにだけあるので、タスク（コンテナ）が入れ替わると 0 に戻ります
- パスワードで開いた・失敗した・上限に届いた、をログ（標準出力）に出します。パスワードの値は出しません。ECS では CloudWatch Logs で見られます

手元で試すときは、試す用のパスワードを .env に `APP_PASSWORD=...` と書いて渡します（.env は .gitignore と .dockerignore に入っています）。

```bash
docker run --rm -p 8501:8501 -e APP_MODE=demo --env-file .env kakeibo
```

AWS の ECS で動かすときのタスク定義の例は deploy/task-definition.json です（アカウント ID は 123456789012 のダミー）。公開用のパスワードはこのファイルにもタスク定義の画面にも書かず、Systems Manager の Parameter Store に SecureString（/kakeibo/app-password）で置き、タスク定義の「シークレット」で `APP_PASSWORD` に渡します。タスク実行ロールには、このパラメータを読む許可（ssm:GetParameters）が要ります。

## よくあるつまずき

- 初めて起動すると、ターミナルで Email を聞かれる: 空のまま Enter を押せば進みます
- Windows で `.venv\Scripts\activate` が「スクリプトの実行が無効」で止まる: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` を 1 回打ってからやり直します
- Windows で `streamlit run app.py` が止められる: 代わりに `python -m streamlit run app.py` で起動します
- `ModuleNotFoundError: No module named 'streamlit'`: `.venv` を有効にし忘れています。有効にすると、行の頭に `(.venv)` が付きます
- ターミナルの URL が http://localhost:8502 になる: 前に起動した家計簿が 8501 で動いたままです（Streamlit は空いている次の番号で黙って開きます）。前の 8501 のタブを見ていると、古いほうの家計簿を触ることになります。前のターミナルで Ctrl + C で止めてから起動し直します。`--server.port 8501` を付けて起動すると、空いていないときは「Port 8501 is not available」と出て止まります
- 収支が空で始まった: kakeibo.db が別の場所にあります。`KAKEIBO_DB_PATH` を渡したか、別のフォルダで起動していないかを見ます
- 為替が「つながりませんでした」になる: ネットにつながっていないか、API が止まっています。円の欄から入れられます

## できること

- 日付・区分（収入・支出）・金額・メモ・カテゴリを入れて「追加」で一覧に足す
- 収入・支出・残高の合計を出す。見出しには全体の残高を出す
- メモは 100 字まで（外貨の行は、そのあとに元の金額とレートの注記が付く）
- 「月」を選ぶと、合計と一覧がその月だけになる（「すべて」で全部）
- 一覧は新しい日付が上（同じ日付なら、あとから入れた行が上）
- 「直す・消す」で、id を選んだ 1 行だけを直す・消す
- 「外貨の支出を入れる」で、ドルなどの金額をその日の為替レートで円にして足す
- 一覧の日付に祝日の印を付け、今月の祝日を出す
- 閉じて開き直しても、収支が残る

為替と祝日はネットの API から取ります（どちらも登録・キーは要りません）。取れないときも画面は止まらず、円の欄から入れられます。

## データ

収支は app.py と同じフォルダの kakeibo.db（SQLite のデータベース）の records 表に残ります（`KAKEIBO_DB_PATH` を渡したときはその場所）。
列は id（自動で付く番号）・date（日付）・kind（区分）・amount（金額）・memo（メモ）・category（カテゴリ。前からある行は「未分類」）です。
kakeibo.db は自分の本物のお金の記録なので、.gitignore に書いて GitHub には上げていません。無いときは起動したときに空の表を作ります。

前のダンジョンまでの kakeibo.csv（列は 日付,区分,金額,メモ）があれば、kakeibo.db を初めて作るときに 1 回だけ取り込みます。取り込んだあとの kakeibo.csv は使わないので、消してもかまいません（.gitignore にはそのまま残しています）。
kakeibo.csv に読めない行（金額が数字でない、日付が 2026-11-20 の形でない、区分が「収入」「支出」でない、列が足りない など）があると、画面に何行目かを出して止まり、kakeibo.db は作りません。直してから起動し直すと取り込みます。kakeibo.csv は utf-8 で保存します。Excel では「CSV UTF-8」で保存します（ふつうの「CSV」は Shift_JIS になり、読めずに止まります）。
kakeibo.db の中は、Cursor の拡張機能「SQLite Viewer」で開くと表で見られます。試しに消す・直す前は、kakeibo.db をコピーしておくと戻せます。

見本で試すなら、kakeibo.db が無い状態で、sample.csv（作り物の 3 行）を kakeibo.csv にコピーしてから起動します。

```powershell
Copy-Item sample.csv kakeibo.csv   # Windows
```

```bash
cp sample.csv kakeibo.csv   # Mac
```

## 使っている API

| 用途 | API | 呼ぶ URL の例 |
| --- | --- | --- |
| 為替レート（rates.py） | [Frankfurter](https://frankfurter.dev/)（欧州中央銀行の参考レート。無料・キー不要） | `https://api.frankfurter.dev/v2/rates?base=USD&quotes=JPY&date=2026-11-20&providers=ECB` |
| 祝日（holidays.py） | [holidays-jp](https://holidays-jp.github.io/)（日本の祝日。無料・キー不要） | `https://holidays-jp.github.io/api/v1/2026/date.json` |

- 為替は、土日などレートの出ない日を頼むと、その前の営業日のレートが返ります。メモに使ったレートの日付を残します
- 同じ通貨・日付のレートは 1 時間、祝日は 1 日、覚えておいて呼び直しません
- レートは参考の値です。カードの明細の円の金額とは少しずれます
- 円にすると 1 円より少ない金額（少しの韓国ウォンなど）は入れません
- 祝日を取れなかった年は、画面を開いている間は呼び直しません。起動し直すと、もう一度試します
- 為替の返事が思っていた形でないとき（リストでない・rate が無い・数でない）も、画面は止まらず円の欄から入れられます

## 作るときの決まり

何を作るかは SPEC.md、手で確かめる表は checklist.md、出してよいかを決めたメモは acceptance.md、AI に作業を頼むときの決まり（SQL は storage.py だけ・確かめ方は `python -m pytest`・kakeibo.db は上げない など）は AGENTS.md、マージの前に見る観点は REVIEW.md、版ごとの変更は CHANGELOG.md に書いています。

## 確かめ方

受け入れ条件ごとの確認表は checklist.md にあります。画面で 1 行ずつ操作して確かめ、画面を通さずに確かめられることは下の pytest で見ます。ざっと通すなら次の順です。

1. 支出 1200 ランチ を追加する
2. 収入 3000 フリマ を追加する
3. 「直す・消す」でランチの行の id を選び、金額を 1500 にして「直す」を押す
4. ターミナルで Ctrl + C で止め、`streamlit run app.py` で起動し直す
5. 2 行が残り、ランチが 1500 円になっていて、合計が手で計算した数と同じなら OK
6. 「外貨の支出を入れる」で 12.50 USD を足し、メモのレートを掛けた円の金額で一覧に入れば OK。祝日の日付の行には「祝日」の列に名前が出る

## テスト

`.venv` を有効にしたまま、pytest を入れて回します。Windows では `pytest` だけだとアプリ制御で止められることがあるので、`python -m pytest` で回します。

```bash
pip install pytest
python -m pytest
```

tests/ のテストは、Streamlit の AppTest で app.py を動かし、入力欄の決まり・合計が手計算と合うこと・開き直しても収支が残ること・選んだ 1 行だけが直る・消えることを確かめます。
storage.py では、' の入ったメモもそのまま入ること、kakeibo.csv の取り込みが 1 回だけなこと・読めない CSV では kakeibo.db を残さないこと、カテゴリ列の無い古い kakeibo.db に列が足されることも確かめます。上げないファイルが .gitignore に、イメージに入れないファイルが .dockerignore にあることも確かめます。
validation.py の入力チェック（金額は 1 円以上の整数・区分・メモは 100 字まで）と、外貨を円にするときの四捨五入・メモの注記（tests/test_rates.py。レートは偽物の関数で渡す）も確かめます。画面の文言と選択肢が constants.py から来ていることも確かめます。
為替の通信は偽物に差し替えて、成功・タイムアウト・見つからない（404）・JSON でない・思っていた形でない返事のそれぞれで、RateError になって画面が止まらないことを確かめます（tests/test_rates.py）。
公開版は、パスワードを入れるまで収支を出さないこと・`APP_PASSWORD` が無いと開かないこと・見本の 3 行だけで始まり、本物の kakeibo.db や `KAKEIBO_DB_PATH` を読まないこと・同じ接続元は失敗が 5 回で入れなくなり、別の接続元は入れることを確かめます（tests/test_demo.py）。上限の数え方とログは tests/test_guard.py、為替の呼び出しの上限は tests/test_app.py で見ます。
為替と祝日は、ネットにつながらないときに画面が止まらず円で入れられること、レートを取れたら円にして保存すること、祝日の印と今月分への絞り込みを確かめます。
テストは一時フォルダの kakeibo.db を使うので、自分の kakeibo.db は書き換えません。テストは外のネットに出ません（requests.get を塞いでいます）。
Python 3.10・3.12・3.14 で確かめました（Streamlit 1.65〜1.67）。

## このリポジトリについて（ギルドのスターター）

AI駆動開発ギルドの作品づくり「家計簿アプリをつくる」のスターターです。「家計簿アプリの土台をつくる」（ダンジョン 1〜3）と、その続きの「データと外部連携」（ダンジョン 1・2）・「チームの開発の型」（ダンジョン 1〜5）・「品質とリファクタ」（ダンジョン 1〜4）・「クラウドに公開」（ダンジョン 1〜4）のタグがあります。
ダンジョンの区切りごとにタグを置いているので、どのダンジョンからでも始められます。
main と `cloud-04-done`（クラウドに公開 ダンジョン 4 の完成形）は同じ中身です。

### タグの一覧

| タグ | 地点 | 入っているもの |
| --- | --- | --- |
| `kakeibo-base-01-start` | ダンジョン 1 を始める前 | README.md・LICENSE だけ |
| `kakeibo-base-01-done` | ダンジョン 1 の完成形（入力欄と一覧の画面） | app.py・tests/ |
| `kakeibo-base-02-done` | ダンジョン 2 の完成形（追加・合計・CSV に保存） | app.py・storage.py・tests/ |
| `kakeibo-base-03-done` | ダンジョン 3 の完成形（GitHub に上げる形） | 上に加えて requirements.txt・.gitignore・sample.csv |
| `data-01-done` | データと外部連携 ダンジョン 1 の完成形（保存先を SQLite に。追加・一覧・直す・消す・カテゴリ） | storage.py が SQLite（kakeibo.db の records 表）。.gitignore に kakeibo.db |
| `data-02-done` | データと外部連携 ダンジョン 2 の完成形（外貨を円にして保存・祝日の印） | 上に加えて rates.py・holidays.py。requirements.txt に requests |
| `team-01-done` | チームの開発の型 ダンジョン 1 の完成形（作るものを言葉にする） | 上に加えて SPEC.md・AGENTS.md・summary.py（合計の計算を app.py から分けた） |
| `team-02-done` | チームの開発の型 ダンジョン 2 の完成形（一覧を新しい日付順に） | storage.py の load_records が新しい日付順（同じ日付はあとから入れた行が上） |
| `team-03-done` | チームの開発の型 ダンジョン 3 の完成形（月で絞り込む） | summary.py に months・in_month。画面に「月」の選択 |
| `team-04-done` | チームの開発の型 ダンジョン 4 の完成形（メモは 100 字まで） | 上に加えて REVIEW.md（マージ前に見る観点）。メモの入力欄が 100 字まで |
| `team-05-done` | チームの開発の型 ダンジョン 5 の完成形（見出しに残高・v0.1.0 の区切り） | 上に加えて CHANGELOG.md。見出しが「うちの家計簿（残高 …円）」 |
| `quality-01-done` | 品質とリファクタ ダンジョン 1 の完成形（確認表と pytest を入れる） | 上に加えて checklist.md・validation.py（入力チェック）・tests/test_validation.py・tests/test_rates.py。外貨の円換算を四捨五入に |
| `quality-02-done` | 品質とリファクタ ダンジョン 2 の完成形（リファクタと SPEC の同期） | 上に加えて constants.py（画面の文言と選択肢）。円換算の段取りを rates.py の convert に。SPEC.md・AGENTS.md・README を今のコードに合わせた |
| `quality-03-done` | 品質とリファクタ ダンジョン 3 の完成形（人が起動できる README） | 上に加えて .env.example。README に clone からの起動・設定・よくあるつまずき。kakeibo.db の場所を環境変数 KAKEIBO_DB_PATH で変えられる。.gitignore に .env |
| `quality-04-done` | 品質とリファクタ ダンジョン 4 の完成形（総点検と受け入れレビュー） | 上に加えて acceptance.md（受け入れのメモ）。tests/test_rates.py に偽物の通信のテスト。為替の返事が思っていた形でないときも RateError にする |
| `cloud-01-done` | クラウドに公開 ダンジョン 1 の完成形（アプリをコンテナに詰める） | 上に加えて Dockerfile・.dockerignore（kakeibo.db・kakeibo.csv・.env を入れない）・compose.yaml（KAKEIBO_DB_PATH を /data/kakeibo.db にして volume に残す） |
| `cloud-02-done` | クラウドに公開 ダンジョン 2 の完成形（鍵と道具をそろえる） | 上に加えて deploy/iam-kakeibo-deploy.json（IAM ユーザーに足す、kakeibo に絞った許可の例。アプリのコードは変えない） |
| `cloud-03-done` | クラウドに公開 ダンジョン 3 の完成形（公開して、その日に止める） | 上に加えて公開版（APP_MODE=demo。見本のデータだけ・止めると消える・APP_PASSWORD で開く）と guard.py・deploy/task-definition.json（タスク定義の例。アカウント ID はダミー）。.env.example に APP_MODE・APP_PASSWORD |
| `cloud-04-done` | クラウドに公開 ダンジョン 4 の完成形（守って、最後に片付ける） | guard.py にパスワードの失敗と為替の呼び出しの上限・ログ。deploy/task-definition.json のパスワードを Parameter Store から渡す形に |

### 始めるダンジョンと使うタグ

| 始めるダンジョン | 使うタグ |
| --- | --- |
| ダンジョン 1「家計簿の画面を作る」 | `kakeibo-base-01-start` |
| ダンジョン 2「家計簿を動く形にする」 | `kakeibo-base-01-done` |
| ダンジョン 3「家計簿を GitHub に上げる」 | `kakeibo-base-02-done` |
| データと外部連携 ダンジョン 1「データを残す SQLite と CRUD」 | `kakeibo-base-03-done` |
| データと外部連携 ダンジョン 2「外の API からデータを取る」 | `data-01-done` |
| チームの開発の型 ダンジョン 1「作るものを言葉にする」 | `data-02-done` |
| チームの開発の型 ダンジョン 2「Issue から始めて PR で閉じる」 | `team-01-done` |
| チームの開発の型 ダンジョン 3「小さな Issue で直し続ける」 | `team-02-done` |
| チームの開発の型 ダンジョン 4「マージの前に見る習慣」 | `team-03-done` |
| チームの開発の型 ダンジョン 5「ぶつかっても進める」 | `team-04-done` |
| 品質とリファクタ ダンジョン 1「確認表と pytest を入れる」 | `team-05-done` |
| 品質とリファクタ ダンジョン 2「リファクタと SPEC の同期」 | `quality-01-done` |
| 品質とリファクタ ダンジョン 3「人が起動できる README」 | `quality-02-done` |
| 品質とリファクタ ダンジョン 4「総点検と受け入れレビュー」 | `quality-03-done` |
| クラウドに公開 ダンジョン 1「アプリをコンテナに詰める」 | `quality-04-done` |
| クラウドに公開 ダンジョン 2「鍵と道具をそろえる」 | `cloud-01-done` |
| クラウドに公開 ダンジョン 3「公開して、その日に止める」 | `cloud-02-done` |
| クラウドに公開 ダンジョン 4「守って、最後に片付ける」 | `cloud-03-done` |

### 途中から入る

使うタグを選んで、`kakeibo` という名前のフォルダに clone します。下の例はダンジョン 2 から始めるとき（`kakeibo-base-01-done`）です。

Windows（PowerShell）:

```powershell
git clone --branch kakeibo-base-01-done --depth 1 https://github.com/aoi-yoneda/guild-kakeibo-starter.git kakeibo
cd kakeibo
Remove-Item -Recurse -Force .git
```

Mac（ターミナル）:

```bash
git clone --branch kakeibo-base-01-done --depth 1 https://github.com/aoi-yoneda/guild-kakeibo-starter.git kakeibo
cd kakeibo
rm -rf .git
```

clone のときに `detached HEAD` の長い注意が出ますが、タグを取り出したときのいつもの表示なので気にしなくて大丈夫です。
`.git` を消すのは、このフォルダを自分の家計簿として育てるためです。消さないと、ダンジョン 3 で `git push` したときの上げ先がこのスターターのままになります。
データと外部連携・チームの開発の型から入るときは、clone したフォルダを自分の GitHub の空のリポジトリ kakeibo に上げてから始めます（上げ方は「家計簿アプリの土台をつくる」のダンジョン 3）。
Git を使わずに取るなら、GitHub の画面でタグを選び、Code → Download ZIP でも同じものが手に入ります。

### 自分のコードと比べる

ダンジョンを終えたら、そのダンジョンの完成形のタグと見比べられます。ダンジョンの間の差分は GitHub の比較の画面で見られます。

- ダンジョン 1: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/kakeibo-base-01-start...kakeibo-base-01-done
- ダンジョン 2: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/kakeibo-base-01-done...kakeibo-base-02-done
- ダンジョン 3: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/kakeibo-base-02-done...kakeibo-base-03-done
- データと外部連携 ダンジョン 1: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/kakeibo-base-03-done...data-01-done
- データと外部連携 ダンジョン 2: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/data-01-done...data-02-done
- チームの開発の型 ダンジョン 1: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/data-02-done...team-01-done
- チームの開発の型 ダンジョン 2: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/team-01-done...team-02-done
- チームの開発の型 ダンジョン 3: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/team-02-done...team-03-done
- チームの開発の型 ダンジョン 4: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/team-03-done...team-04-done
- チームの開発の型 ダンジョン 5: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/team-04-done...team-05-done
- 品質とリファクタ ダンジョン 1: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/team-05-done...quality-01-done
- 品質とリファクタ ダンジョン 2: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/quality-01-done...quality-02-done
- 品質とリファクタ ダンジョン 3: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/quality-02-done...quality-03-done
- 品質とリファクタ ダンジョン 4: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/quality-03-done...quality-04-done
- クラウドに公開 ダンジョン 1: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/quality-04-done...cloud-01-done
- クラウドに公開 ダンジョン 2: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/cloud-01-done...cloud-02-done
- クラウドに公開 ダンジョン 3: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/cloud-02-done...cloud-03-done
- クラウドに公開 ダンジョン 4: https://github.com/aoi-yoneda/guild-kakeibo-starter/compare/cloud-03-done...cloud-04-done

完成形はひとつの答えの例です。自分のコードが違っていても、ダンジョンのクリア条件を満たしていれば大丈夫です。
