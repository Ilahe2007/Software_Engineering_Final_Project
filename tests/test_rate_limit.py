"""Per-IP limits on login, register and password change (app/auth/rate_limit.py)."""
import threading

import pytest

from app import create_app
from app.auth import rate_limit
from app.auth.rate_limit import SlidingWindowLimiter, parse_limit
from app.auth.tokens import create_access_token
from app.config import TestingConfig
from app.extensions import db
from app.models import User
from conftest import TEST_PASSWORD

PROXY_SECRET = "proxy-secret-for-tests-at-least-32-bytes"
NEW_PASSWORD = "a-brand-new-long-passphrase"


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


# --- the limiter itself ---------------------------------------------------------

def test_parse_limit_reads_attempts_and_seconds():
    assert parse_limit("10/60") == (10, 60)


@pytest.mark.parametrize("text", ["10", "ten/60", "10/60/1", "0/60", "5/0", "-1/60", ""])
def test_parse_limit_rejects_bad_values(text):
    with pytest.raises(ValueError):
        parse_limit(text)


def test_attempts_over_the_limit_are_refused_until_the_window_moves_on():
    clock = FakeClock()
    limiter = SlidingWindowLimiter({"login": "3/60"}, clock=clock)

    assert [limiter.hit("login", "1.2.3.4") for _ in range(3)] == [0, 0, 0]
    clock.now += 20
    assert limiter.hit("login", "1.2.3.4") == 40  # the first attempt leaves the window in 40 s

    clock.now += 40
    assert limiter.hit("login", "1.2.3.4") == 0


def test_a_refused_attempt_does_not_extend_the_wait():
    clock = FakeClock()
    limiter = SlidingWindowLimiter({"login": "1/60"}, clock=clock)
    limiter.hit("login", "1.2.3.4")

    for _ in range(5):
        clock.now += 10
        limiter.hit("login", "1.2.3.4")

    clock.now += 10
    assert limiter.hit("login", "1.2.3.4") == 0


def test_ips_and_endpoints_have_separate_counters():
    limiter = SlidingWindowLimiter({"login": "1/60", "register": "1/60"}, clock=FakeClock())

    assert limiter.hit("login", "1.1.1.1") == 0
    assert limiter.hit("login", "2.2.2.2") == 0
    assert limiter.hit("register", "1.1.1.1") == 0
    assert limiter.hit("login", "1.1.1.1") > 0


def test_ips_without_recent_attempts_are_forgotten(monkeypatch):
    monkeypatch.setattr(rate_limit, "PRUNE_ABOVE_KEYS", 3)
    clock = FakeClock()
    limiter = SlidingWindowLimiter({"login": "5/60"}, clock=clock)
    for number in range(3):
        limiter.hit("login", f"10.0.0.{number}")

    clock.now += 61
    limiter.hit("login", "10.0.0.100")
    limiter.hit("login", "10.0.0.101")

    assert set(limiter._attempts["login"]) == {"10.0.0.100", "10.0.0.101"}


def test_parallel_requests_cannot_slip_past_the_limit():
    limiter = SlidingWindowLimiter({"login": "10/60"})
    results = []
    start = threading.Barrier(30)

    def attempt():
        start.wait()
        results.append(limiter.hit("login", "1.2.3.4"))

    threads = [threading.Thread(target=attempt) for _ in range(30)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results.count(0) == 10


# --- through the API -------------------------------------------------------------

@pytest.fixture
def limited_app(monkeypatch):
    monkeypatch.setattr(TestingConfig, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(TestingConfig, "RATE_LIMITS", {"login": "3/60", "register": "2/3600", "password": "2/900"})
    monkeypatch.setattr(TestingConfig, "FLASK_PROXY_SECRET", PROXY_SECRET)
    app = create_app("testing")
    with app.app_context():
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def limited_client(limited_app):
    return limited_app.test_client()


@pytest.fixture
def account(limited_app):
    from werkzeug.security import generate_password_hash

    user = User(
        email="ali@ufaz.az",
        full_name="Ali Aliyev",
        password_hash=generate_password_hash(TEST_PASSWORD, method="pbkdf2:sha256:1000"),
        role="student",
    )
    db.session.add(user)
    db.session.commit()
    return user


def _login(client, password=TEST_PASSWORD, ip="203.0.113.7", headers=None):
    return client.post(
        "/api/v1/auth/login",
        json={"email": "ali@ufaz.az", "password": password},
        headers=headers or {},
        environ_base={"REMOTE_ADDR": ip},
    )


def _bearer(app, user):
    token = create_access_token(user, app.config["SECRET_KEY"], app.config["JWT_ACCESS_MINUTES"])
    return {"Authorization": f"Bearer {token}"}


def _via_frontend(visitor_ip, secret=PROXY_SECRET):
    return {"X-Proxy-Secret": secret, "X-Client-IP": visitor_ip}


def test_the_fourth_login_from_one_ip_gets_429_with_retry_after(limited_client, account):
    statuses = [_login(limited_client, password="wrong-password-123").status_code for _ in range(2)]
    statuses.append(_login(limited_client).status_code)

    blocked = _login(limited_client)

    assert statuses == [401, 401, 200]
    assert blocked.status_code == 429
    assert blocked.get_json()["error"] == "Too Many Requests"
    assert 1 <= int(blocked.headers["Retry-After"]) <= 60


def test_the_ip_limit_does_not_lock_the_account(limited_client, account):
    for _ in range(4):
        _login(limited_client, ip="203.0.113.7")

    assert _login(limited_client, ip="198.51.100.9").status_code == 200
    db.session.refresh(account)
    assert account.failed_login_count == 0


def test_another_connection_ip_has_its_own_limit(limited_client, account):
    for _ in range(3):
        _login(limited_client, ip="203.0.113.7")

    assert _login(limited_client, ip="203.0.113.7").status_code == 429
    assert _login(limited_client, ip="198.51.100.9").status_code == 200


def test_visitors_behind_the_frontend_are_counted_one_by_one(limited_client, account):
    frontend_ip = "10.0.0.5"
    for _ in range(3):
        _login(limited_client, ip=frontend_ip, headers=_via_frontend("192.0.2.10"))

    assert _login(limited_client, ip=frontend_ip, headers=_via_frontend("192.0.2.10")).status_code == 429
    assert _login(limited_client, ip=frontend_ip, headers=_via_frontend("192.0.2.11")).status_code == 200


def test_a_wrong_proxy_secret_cannot_pick_the_counted_ip(limited_client, account):
    for number in range(3):
        _login(limited_client, headers=_via_frontend(f"192.0.2.{number}", secret="guessed-secret"))

    assert _login(limited_client, headers=_via_frontend("192.0.2.99", secret="guessed-secret")).status_code == 429


def test_the_client_ip_header_alone_is_ignored(limited_client, account):
    for number in range(3):
        _login(limited_client, headers={"X-Client-IP": f"192.0.2.{number}"})

    assert _login(limited_client, headers={"X-Client-IP": "192.0.2.99"}).status_code == 429


def test_a_malformed_client_ip_falls_back_to_the_connection_ip(limited_client, account):
    for _ in range(3):
        _login(limited_client, headers=_via_frontend("not-an-ip"))

    assert _login(limited_client, headers=_via_frontend("192.0.2.50")).status_code == 200
    assert _login(limited_client).status_code == 429


def test_without_a_configured_secret_the_header_is_never_trusted(monkeypatch, limited_app):
    monkeypatch.setitem(limited_app.config, "FLASK_PROXY_SECRET", None)
    client = limited_app.test_client()
    for number in range(3):
        _login(client, headers=_via_frontend(f"192.0.2.{number}", secret=""))

    assert _login(client, headers=_via_frontend("192.0.2.99", secret="")).status_code == 429


def test_registration_is_limited_and_the_refused_account_is_not_created(limited_client):
    def register(number):
        return limited_client.post(
            "/api/v1/auth/register",
            json={"email": f"new{number}@ufaz.az", "password": TEST_PASSWORD, "full_name": f"New {number}"},
            environ_base={"REMOTE_ADDR": "203.0.113.7"},
        )

    statuses = [register(number).status_code for number in range(3)]

    assert statuses == [201, 201, 429]
    assert db.session.query(User).filter_by(email="new2@ufaz.az").first() is None


def test_password_changes_are_limited_before_the_password_is_checked(limited_app, limited_client, account):
    headers = _bearer(limited_app, account)

    def change(current):
        return limited_client.post(
            "/api/v1/auth/password",
            json={"current_password": current, "new_password": NEW_PASSWORD},
            headers=headers,
            environ_base={"REMOTE_ADDR": "203.0.113.7"},
        )

    statuses = [change("wrong-password-123").status_code for _ in range(2)]
    blocked = change(TEST_PASSWORD)

    assert statuses == [403, 403]
    assert blocked.status_code == 429
    db.session.refresh(account)
    assert account.failed_login_count == 2  # the refused attempt never reached the password check


def test_unauthenticated_password_requests_use_up_the_limit_too(limited_client):
    for _ in range(2):
        limited_client.post("/api/v1/auth/password", json={}, environ_base={"REMOTE_ADDR": "203.0.113.7"})

    response = limited_client.post("/api/v1/auth/password", json={}, environ_base={"REMOTE_ADDR": "203.0.113.7"})

    assert response.status_code == 429


def test_other_endpoints_are_not_limited(limited_app, limited_client, account):
    headers = _bearer(limited_app, account)

    statuses = {limited_client.get("/api/v1/auth/me", headers=headers).status_code for _ in range(10)}

    assert statuses == {200}


def test_the_limiter_is_off_in_the_default_test_config(app, client):
    assert "rate_limiter" not in app.extensions


def test_a_short_proxy_secret_stops_the_app_from_starting(monkeypatch):
    monkeypatch.setattr(TestingConfig, "FLASK_PROXY_SECRET", "too-short")

    with pytest.raises(RuntimeError, match="FLASK_PROXY_SECRET"):
        create_app("testing")


def test_a_malformed_limit_stops_the_app_from_starting(monkeypatch):
    monkeypatch.setattr(TestingConfig, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(TestingConfig, "RATE_LIMITS", {"login": "lots", "register": "1/60", "password": "1/60"})

    with pytest.raises(ValueError, match="attempts/seconds"):
        create_app("testing")


# --- behind the hosting proxy (TRUSTED_PROXY_HOPS) --------------------------------

@pytest.fixture
def proxied_client(monkeypatch, limited_app):
    monkeypatch.setattr(TestingConfig, "TRUSTED_PROXY_HOPS", 1)
    monkeypatch.setattr(TestingConfig, "FLASK_PROXY_SECRET", None)
    app = create_app("testing")
    return app.test_client()


def _login_through_proxy(client, forwarded_for):
    return client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@ufaz.az", "password": TEST_PASSWORD},
        headers={"X-Forwarded-For": forwarded_for},
        environ_base={"REMOTE_ADDR": "10.1.2.3"},  # Render's proxy, the same for every caller
    )


def test_behind_the_proxy_each_caller_has_its_own_limit(proxied_client):
    for _ in range(3):
        _login_through_proxy(proxied_client, "203.0.113.7")

    assert _login_through_proxy(proxied_client, "203.0.113.7").status_code == 429
    assert _login_through_proxy(proxied_client, "198.51.100.9").status_code == 401


def test_behind_the_proxy_a_caller_cannot_fake_its_ip(proxied_client):
    for number in range(3):
        _login_through_proxy(proxied_client, f"192.0.2.{number}, 203.0.113.7")

    assert _login_through_proxy(proxied_client, "192.0.2.99, 203.0.113.7").status_code == 429


def test_without_trusted_hops_x_forwarded_for_is_ignored(limited_client):
    for number in range(3):
        _login(limited_client, headers={"X-Forwarded-For": f"192.0.2.{number}"})

    assert _login(limited_client, headers={"X-Forwarded-For": "192.0.2.99"}).status_code == 429
