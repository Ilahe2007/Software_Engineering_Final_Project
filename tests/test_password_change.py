"""POST /api/v1/auth/password: changing my own password."""
from app.extensions import db
from conftest import TEST_PASSWORD

PASSWORD = "/api/v1/auth/password"
LOGIN = "/api/v1/auth/login"
ME = "/api/v1/auth/me"
NEW_PASSWORD = "a-brand-new-passphrase"


def _change(client, headers, current=TEST_PASSWORD, new=NEW_PASSWORD, **extra):
    body = {"current_password": current, "new_password": new, **extra}
    return client.post(PASSWORD, json=body, headers=headers)


def _login(client, email, password):
    return client.post(LOGIN, json={"email": email, "password": password})


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_change_password_returns_a_working_token(client, student_user, student_headers):
    response = _change(client, student_headers)
    assert response.status_code == 200
    body = response.get_json()
    assert body["token_type"] == "Bearer"
    assert client.get(ME, headers=_bearer(body["access_token"])).status_code == 200


def test_new_password_works_and_old_one_does_not(client, student_user, student_headers):
    _change(client, student_headers)
    assert _login(client, student_user.email, NEW_PASSWORD).status_code == 200
    assert _login(client, student_user.email, TEST_PASSWORD).status_code == 401


def test_every_old_session_ends(client, student_user, student_headers, headers_for):
    other_device = headers_for(student_user)
    _change(client, student_headers)
    assert client.get(ME, headers=student_headers).status_code == 401
    assert client.get(ME, headers=other_device).status_code == 401


def test_new_password_is_stored_as_a_fresh_hash(client, student_user, student_headers):
    old_hash = student_user.password_hash
    _change(client, student_headers)
    db.session.refresh(student_user)
    assert student_user.password_hash.startswith("scrypt:")
    assert student_user.password_hash != old_hash
    assert NEW_PASSWORD not in student_user.password_hash


def test_needs_login(client):
    assert client.post(PASSWORD, json={"current_password": "x", "new_password": NEW_PASSWORD}).status_code == 401


def test_wrong_current_password_changes_nothing(client, student_user, student_headers):
    response = _change(client, student_headers, current="not-my-password")
    assert response.status_code == 403
    assert _login(client, student_user.email, TEST_PASSWORD).status_code == 200
    # A refused attempt does not end the session.
    assert client.get(ME, headers=student_headers).status_code == 200


def test_wrong_current_passwords_count_toward_the_lockout(app, client, student_user, student_headers):
    for _ in range(app.config["MAX_FAILED_LOGINS"]):
        assert _change(client, student_headers, current="guess-guess-guess").status_code == 403

    # Locked: even the right current password is refused, here and at /login.
    assert _change(client, student_headers).status_code == 429
    assert _login(client, student_user.email, TEST_PASSWORD).status_code == 429


def test_new_password_follows_the_registration_rules(client, student_user, student_headers):
    for weak, reason in (("short", "at least"), ("Password123", "common"), (student_user.email, "email")):
        response = _change(client, student_headers, new=weak)
        assert response.status_code == 400
        assert reason in response.get_json()["details"]["new_password"]


def test_new_password_must_differ_from_the_current_one(client, student_headers):
    response = _change(client, student_headers, new=TEST_PASSWORD)
    assert response.status_code == 400
    assert "different" in response.get_json()["details"]["new_password"]


def test_cannot_change_someone_elses_password(client, student_headers, admin_user):
    response = _change(client, student_headers, user_id=admin_user.id)
    assert response.status_code == 400
    assert "user_id" in response.get_json()["details"]["unknown_fields"]


def test_missing_fields_are_reported_together(client, student_headers):
    response = client.post(PASSWORD, json={}, headers=student_headers)
    assert response.status_code == 400
    assert set(response.get_json()["details"]) == {"current_password", "new_password"}
