import hmac
import logging
import sys
import threading
import time

import streamlit as st

# 公開版の出来事をログ（標準出力）に出す。ECS では CloudWatch Logs に届く。パスワードの値は出さない
log = logging.getLogger("kakeibo")
if not log.handlers:
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s kakeibo %(message)s"))
    log.addHandler(_handler)
    log.setLevel(logging.INFO)
    log.propagate = False  # Streamlit のログと二重に出さない


def password_ok(typed, password):
    """入れたパスワードが合っているか。比べる時間で中身を推し量られないように compare_digest で比べる"""
    return bool(password) and hmac.compare_digest(typed.encode(), password.encode())


def client_ip():
    """接続元の IP。手元（localhost）は None になるので "local" にまとめる

    ECS ではロードバランサーを置かず、タスクのパブリック IP に直接つなぐので、通信の相手の IP がそのまま入る。
    X-Forwarded-For などのヘッダーは、送る側がいくらでも書き換えられるので見ない
    """
    ip = st.context.ip_address
    # 文字列でないとき（画面を通さないテストなど）も "local" にする
    return ip if isinstance(ip, str) and ip else "local"


class Limiter:
    """window 秒の間に limit 回まで数える。アプリ全体で 1 つを共有する

    数はメモリにだけあるので、タスク（コンテナ）が入れ替わると 0 に戻る
    """

    def __init__(self, limit, window, clock=time.monotonic):
        self.limit = limit
        self.window = window
        self.clock = clock
        self._times = []
        self._lock = threading.Lock()

    def _drop_old(self):
        start = self.clock() - self.window
        self._times = [t for t in self._times if t > start]

    def full(self):
        """上限に届いているか"""
        with self._lock:
            self._drop_old()
            return len(self._times) >= self.limit

    def hit(self):
        """1 回数える。上限に届いていたら数えずに False を返す"""
        with self._lock:
            self._drop_old()
            if len(self._times) >= self.limit:
                return False
            self._times.append(self.clock())
            return True

    def count(self):
        with self._lock:
            self._drop_old()
            return len(self._times)


class PerClient:
    """接続元ごとに Limiter を 1 つずつ持つ。誰かが上限に届いても、ほかの接続元は使える"""

    def __init__(self, limit, window, clock=time.monotonic):
        self.limit = limit
        self.window = window
        self.clock = clock
        self._by_client = {}
        self._lock = threading.Lock()

    def full(self, client):
        """その接続元が上限に届いているか"""
        with self._lock:
            return self._get(client).full()

    def hit(self, client):
        """その接続元の分を 1 回数える。上限に届いていたら数えずに False を返す"""
        with self._lock:
            return self._get(client).hit()

    def count(self, client):
        with self._lock:
            return self._get(client).count()

    def _get(self, client):
        # 数え終わった（窓から外れて 0 になった）接続元は忘れる。覚える数が増え続けないように
        self._by_client = {k: v for k, v in self._by_client.items() if v.count()}
        if client not in self._by_client:
            self._by_client[client] = Limiter(self.limit, self.window, self.clock)
        return self._by_client[client]
