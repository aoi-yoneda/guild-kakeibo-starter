import shutil
from pathlib import Path

import storage

ROOT = Path(__file__).resolve().parent.parent


def test_gitignore_keeps_out_venv_and_real_data():
    lines = (ROOT / ".gitignore").read_text(encoding="utf-8").split()
    for name in [".venv/", "kakeibo.csv", "kakeibo.db", "__pycache__/"]:
        assert name in lines


def test_requirements_are_only_what_the_app_uses():
    lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").split()
    assert lines == ["streamlit", "pandas", "requests"]


def test_sample_csv_is_imported_into_new_db(csv_path):
    shutil.copy(ROOT / "sample.csv", csv_path)
    storage.init_db()
    records = storage.load_records()
    assert len(records) == 3
    assert [r["金額"] for r in records] == [3800, 1200, 200000]


def test_agents_md_is_short_and_names_the_rules():
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert len(text.splitlines()) <= 40
    for rule in ["storage.py", "python -m pytest", "kakeibo.db"]:
        assert rule in text


def test_review_md_lists_the_checks():
    text = (ROOT / "REVIEW.md").read_text(encoding="utf-8")
    for word in ["符号", "?", "kakeibo.db", "API", "pytest"]:
        assert word in text


def test_screen_words_come_from_constants():
    import constants

    assert storage.CATEGORIES is constants.CATEGORIES
    assert storage.MEMO_MAX == constants.MEMO_MAX == 100
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    # 区分の選択肢や見出しを app.py に直書きしていない
    assert '["収入", "支出"]' not in app
    assert "うちの家計簿" not in app


def test_db_path_can_be_changed_by_environment(tmp_path):
    import os
    import subprocess
    import sys

    target = tmp_path / "data" / "my.db"
    env = dict(os.environ, KAKEIBO_DB_PATH=str(target))
    out = subprocess.run(
        [sys.executable, "-c", "import storage; print(storage.PATH)"],
        cwd=ROOT, env=env, capture_output=True, text=True, check=True,
    )
    assert out.stdout.strip() == str(target)


def test_env_example_has_names_but_no_values():
    lines = (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
    settings = [line for line in lines if line and not line.startswith("#")]
    assert settings == ["KAKEIBO_DB_PATH=", "APP_MODE=", "APP_PASSWORD="]
    assert ".env" in (ROOT / ".gitignore").read_text(encoding="utf-8").split()


def test_dockerignore_keeps_real_data_out_of_the_image():
    lines = (ROOT / ".dockerignore").read_text(encoding="utf-8").split()
    for name in ["kakeibo.db", "kakeibo.csv", ".env", ".git", ".venv"]:
        assert name in lines


def test_dockerfile_has_no_settings_and_installs_requirements_first():
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    # 設定やパスワードは起動するときに外から渡す。イメージに書かない
    assert "ENV " not in text
    assert text.index("COPY requirements.txt") < text.index("COPY . .")
    assert '"app.py"' in text and "0.0.0.0" in text


def test_compose_keeps_db_outside_the_container():
    text = (ROOT / "compose.yaml").read_text(encoding="utf-8")
    assert "KAKEIBO_DB_PATH: /data/kakeibo.db" in text
    assert "kakeibo-data:/data" in text


def test_iam_policy_is_narrowed_to_kakeibo():
    import json

    policy = json.loads((ROOT / "deploy" / "iam-kakeibo-deploy.json").read_text(encoding="utf-8"))
    for statement in policy["Statement"]:
        assert statement["Effect"] == "Allow"
        actions = statement["Action"] if isinstance(statement["Action"], list) else [statement["Action"]]
        assert not any(a.endswith("*") for a in actions)
        if statement["Resource"] == "*":
            # 一覧だけは、名前で絞れない
            assert actions == ["ssm:DescribeParameters"]
        elif "security-group" not in statement["Resource"]:
            assert "kakeibo" in statement["Resource"] or "ecsTaskExecutionRole" in statement["Resource"]


def test_task_definition_example_reads_password_from_parameter_store():
    import json

    text = (ROOT / "deploy" / "task-definition.json").read_text(encoding="utf-8")
    task = json.loads(text)
    app = task["containerDefinitions"][0]
    assert {"name": "APP_MODE", "value": "demo"} in app["environment"]
    # パスワードの値はファイルに書かない（GitHub に上がる）
    assert "APP_PASSWORD" not in [e["name"] for e in app["environment"]]
    assert app["portMappings"][0]["containerPort"] == 8501
    assert "123456789012" in text
    # パスワードは Parameter Store から、タスクを起動するときに渡す
    assert app["secrets"] == [
        {
            "name": "APP_PASSWORD",
            "valueFrom": "arn:aws:ssm:ap-northeast-1:123456789012:parameter/kakeibo/app-password",
        }
    ]
