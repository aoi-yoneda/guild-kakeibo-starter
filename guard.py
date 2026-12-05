import hmac


def password_ok(typed, password):
    """入れたパスワードが合っているか。比べる時間で中身を推し量られないように compare_digest で比べる"""
    return bool(password) and hmac.compare_digest(typed.encode(), password.encode())
