"""DELETE /api/v1/auth/me: deleting my own account."""
from datetime import datetime, timedelta

from werkzeug.security import check_password_hash

from app.extensions import db
from app.models import Booking
from conftest import TEST_PASSWORD

ME = "/api/v1/auth/me"
LOGIN = "/api/v1/auth/login"
REGISTER = "/api/v1/auth/register"
BOOKINGS = "/api/v1/bookings"
AUDIT_LOG = "/api/v1/admin/audit-log"
DAY = "2030-12-02"  # always in the future


def _delete(client, headers, password=TEST_PASSWORD, **extra):
    return client.delete(ME, json={"password": password, **extra}, headers=headers)


def _login(client, email, password=TEST_PASSWORD):
    return client.post(LOGIN, json={"email": email, "password": password})


def _book(client, headers, room_id, start="10:00", end="12:00"):
    return client.post(BOOKINGS, headers=headers, json={
        "room_id": room_id,
        "title": "Robotics club",
        "attendees": 5,
        "start": f"{DAY}T{start}",
        "end": f"{DAY}T{end}",
    })


def test_delete_account_ends_every_session(client, student_user, student_headers, headers_for):
    other_device = headers_for(student_user)
    assert _delete(client, student_headers).status_code == 204
    assert client.get(ME, headers=student_headers).status_code == 401
    assert client.get(ME, headers=other_device).status_code == 401


def test_deleted_account_cannot_log_in_and_the_email_is_free_again(client, student_user, student_headers):
    email = student_user.email
    _delete(client, student_headers)
    assert _login(client, email).status_code == 401

    new_account = {"email": email, "password": "a-fresh-passphrase", "full_name": "Ali Aliyev"}
    assert client.post(REGISTER, json=new_account).status_code == 201


def test_personal_data_is_removed(client, student_user, student_headers):
    user_id, email = student_user.id, student_user.email
    _delete(client, student_headers)
    db.session.refresh(student_user)

    # The row stays (old bookings and the audit log point to it), but nothing personal is left.
    assert student_user.id == user_id
    assert student_user.is_active is False
    assert student_user.email != email
    assert student_user.email.endswith("@deleted.invalid")
    assert student_user.full_name == "Deleted user"
    assert not check_password_hash(student_user.password_hash, TEST_PASSWORD)


def test_future_bookings_are_cancelled_and_the_room_becomes_free(
    client, seeded, student_headers, other_student_headers
):
    booking_id = _book(client, student_headers, seeded["B-204"]).get_json()["id"]
    _delete(client, student_headers)

    booking = db.session.get(Booking, booking_id)
    assert booking.status == "cancelled"
    assert booking.cancelled_at is not None
    assert _book(client, other_student_headers, seeded["B-204"]).status_code == 201


def test_past_bookings_stay_in_the_history(client, seeded, student_user, student_headers):
    started = datetime.now() - timedelta(hours=1)
    past = Booking(
        user_id=student_user.id, room_id=seeded["A-101"], title="Last week's seminar", attendees=10,
        start_time=started, end_time=started + timedelta(hours=2), status="confirmed",
    )
    db.session.add(past)
    db.session.commit()

    _delete(client, student_headers)
    db.session.refresh(past)
    assert past.status == "confirmed"
    assert past.user_id == student_user.id


def test_other_users_bookings_are_not_touched(client, seeded, student_headers, other_student_headers):
    mine = _book(client, student_headers, seeded["B-204"]).get_json()["id"]
    theirs = _book(client, other_student_headers, seeded["B-205"]).get_json()["id"]
    _delete(client, student_headers)
    assert db.session.get(Booking, mine).status == "cancelled"
    assert db.session.get(Booking, theirs).status == "confirmed"


def test_cancellations_reach_the_audit_log(client, seeded, student_user, student_headers, admin_headers):
    booking_id = _book(client, student_headers, seeded["B-204"]).get_json()["id"]
    _delete(client, student_headers)

    records = client.get(AUDIT_LOG, headers=admin_headers).get_json()["records"]
    cancelled = [r for r in records if r["event_type"] == "BookingCancelled"]
    assert len(cancelled) == 1
    assert cancelled[0]["actor_user_id"] == student_user.id
    assert cancelled[0]["details"]["booking"]["id"] == booking_id


def test_needs_login(client):
    assert client.delete(ME, json={"password": TEST_PASSWORD}).status_code == 401


def test_wrong_password_deletes_nothing(client, student_user, student_headers):
    response = _delete(client, student_headers, password="not-my-password")
    assert response.status_code == 403
    assert client.get(ME, headers=student_headers).status_code == 200
    assert _login(client, student_user.email).status_code == 200


def test_wrong_passwords_count_toward_the_lockout(app, client, student_user, student_headers):
    for _ in range(app.config["MAX_FAILED_LOGINS"]):
        assert _delete(client, student_headers, password="guess-guess-guess").status_code == 403

    # Locked: even the right password is refused, here and at /login.
    assert _delete(client, student_headers).status_code == 429
    assert _login(client, student_user.email).status_code == 429


def test_the_only_admin_cannot_delete_their_account(client, admin_user, admin_headers):
    response = _delete(client, admin_headers)
    assert response.status_code == 409
    assert client.get(ME, headers=admin_headers).status_code == 200


def test_an_admin_can_leave_when_another_admin_exists(client, make_user, admin_headers):
    make_user("admin")
    assert _delete(client, admin_headers).status_code == 204


def test_request_body_is_checked(client, student_headers, admin_user):
    missing = client.delete(ME, json={}, headers=student_headers)
    assert missing.status_code == 400
    assert "password" in missing.get_json()["details"]

    someone_else = _delete(client, student_headers, user_id=admin_user.id)
    assert someone_else.status_code == 400
    assert "user_id" in someone_else.get_json()["details"]["unknown_fields"]
    assert client.get(ME, headers=student_headers).status_code == 200
