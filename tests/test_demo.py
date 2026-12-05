import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import constants as c
import guard
import storage

ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app.py")


@pytest.fixture
def demo(monkeypatch):
    """公開版（APP_MODE=demo）にする。DB は conftest の一時フォルダのまま、見本は sample.csv"""
    monkeypatch.setattr(storage, "DEMO", True)
    monkeypatch.setattr(storage, "CSV_PATH", ROOT / "sample.csv")
    monkeypatch.setenv("APP_PASSWORD", "demo-pass")


def run_app():
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    assert not at.exception
    return at


def test_demo_does_not_read_real_data_or_db_path(tmp_path):
    env = dict(os.environ, APP_MODE="demo", KAKEIBO_DB_PATH=str(tmp_path / "real.db"))
    out = subprocess.run(
        [sys.executable, "-c", "import storage; print(storage.PATH); print(storage.CSV_PATH.name)"],
        cwd=ROOT, env=env, capture_output=True, text=True, check=True,
    )
    path, csv_name = out.stdout.split()
    assert Path(path) == Path(tempfile.gettempdir()) / "kakeibo-demo.db"
    assert csv_name == "sample.csv"


def test_demo_without_password_does_not_open(demo, monkeypatch):
    monkeypatch.delenv("APP_PASSWORD")
    at = run_app()
    assert at.error[0].value == c.MSG_NO_PASSWORD
    assert len(at.title) == 0


def test_demo_asks_password_before_showing_records(demo):
    at = run_app()
    assert at.text_input[0].label == "パスワード"
    assert len(at.title) == 0
    at.text_input[0].set_value("wrong").run()
    assert at.error[0].value == c.MSG_WRONG_PASSWORD
    assert len(at.title) == 0


def test_demo_opens_with_sample_rows_and_a_warning(demo):
    at = run_app()
    at.text_input[0].set_value("demo-pass").run()
    assert not at.exception
    assert at.title[0].value.startswith(c.TITLE)
    assert at.warning[0].value == c.MSG_DEMO
    assert len(at.dataframe[0].value) == 3


def test_local_start_does_not_ask_password():
    at = run_app()
    assert at.text_input[0].label == "メモ"
    # 祝日が取れない警告は出る（テストはネットに出ない）が、デモの注意は出ない
    assert c.MSG_DEMO not in [w.value for w in at.warning]


def test_password_is_locked_for_the_client_after_five_failures(demo):
    for _ in range(c.LOGIN_FAIL_MAX):
        at = run_app()
        at.text_input[0].set_value("wrong").run()
        assert at.error[0].value == c.MSG_WRONG_PASSWORD
    # 開き直しても（新しいセッションでも）、同じ接続元には入力欄を出さない
    at = run_app()
    assert at.error[0].value == c.MSG_LOCKED
    assert len(at.text_input) == 0


def test_other_clients_can_still_sign_in_after_someone_is_locked(demo, monkeypatch):
    who = {"ip": "203.0.113.5"}
    monkeypatch.setattr(guard, "client_ip", lambda: who["ip"])
    for _ in range(c.LOGIN_FAIL_MAX):
        at = run_app()
        at.text_input[0].set_value("wrong").run()
    assert run_app().error[0].value == c.MSG_LOCKED
    # 別の接続元は数えられていないので、正しいパスワードで入れる
    who["ip"] = "198.51.100.7"
    at = run_app()
    at.text_input[0].set_value("demo-pass").run()
    assert not at.exception
    assert at.title[0].value.startswith(c.TITLE)
