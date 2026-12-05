import os
import subprocess
import sys
from pathlib import Path

import guard

ROOT = Path(__file__).resolve().parent.parent


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_password_ok_only_for_the_same_password():
    assert guard.password_ok("demo-pass", "demo-pass")
    assert not guard.password_ok("demo", "demo-pass")
    # パスワードが空なら、空を入れても開かない
    assert not guard.password_ok("", "")


def test_limiter_stops_at_the_limit_and_forgets_after_the_window():
    clock = Clock()
    limiter = guard.Limiter(3, 600, clock=clock)
    assert [limiter.hit() for _ in range(4)] == [True, True, True, False]
    assert limiter.full()
    assert limiter.count() == 3
    clock.now = 601
    assert not limiter.full()
    assert limiter.hit()


def test_per_client_counts_each_client_apart():
    clock = Clock()
    per = guard.PerClient(2, 600, clock=clock)
    assert per.hit("203.0.113.5") and per.hit("203.0.113.5")
    assert per.full("203.0.113.5") and not per.hit("203.0.113.5")
    assert not per.full("198.51.100.7")
    # 窓を過ぎると 0 に戻り、覚えていた接続元も忘れる
    clock.now = 601
    assert not per.full("203.0.113.5")
    assert per.count("203.0.113.5") == 0
    assert list(per._by_client) == ["203.0.113.5"]


def test_client_ip_is_local_without_a_connection():
    # 手元（localhost）や画面を通さないテストでは IP が無い
    assert guard.client_ip() == "local"


def test_log_goes_to_stdout():
    # ECS では標準出力が CloudWatch Logs に届く
    code = "import guard; guard.log.warning('パスワードの失敗（10 分で %d／%d 回）', 1, 5)"
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    out = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, check=True
    )
    assert "WARNING kakeibo パスワードの失敗（10 分で 1／5 回）" in out.stdout.decode("utf-8")
