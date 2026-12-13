"""Admin user list (GET /api/v1/auth/users) and blocking (PATCH /api/v1/auth/users/<id>/active)."""
from app.extensions import db
from app.models import Booking
from conftest import TEST_PASSWORD

USERS = "/api/v1/auth/users"
ME = "/api/v1/auth/me"
LOGIN = "/api/v1/auth/login"
BOOKINGS = "/api/v1/bookings"
AUDIT_LOG = "/api/v1/admin/audit-log"
DAY = "2030-12-02"  # always in the future


def _active_url(user_id):
    return f"{USERS}/{user_id}/active"


def _block(client, headers, user_id, active=False):
    return client.patch(_active_url(user_id), json={"is_active": active}, headers=headers)


def _login(client, email):
    return client.post(LOGIN, json={"email": email, "password": TEST_PASSWORD})


def _book(client, headers, room_id):
    response = client.post(BOOKINGS, headers=headers, json={
        "room_id": room_id, "title": "Robotics club", "attendees": 5,
        "start": f"{DAY}T10:00", "end": f"{DAY}T12:00",
    })
    assert response.status_code == 201
    return response.get_json()["id"]


# --- Blocking ---------------------------------------------------------------------------------


def test_blocked_user_loses_every_session_and_cannot_log_in(client, admin_headers, student_user, student_headers):
    response = _block(client, admin_headers, student_user.id)
    assert response.status_code == 200
    assert response.get_json()["user"]["is_active"] is False
    assert client.get(ME, headers=student_headers).status_code == 401
    assert _login(client, student_user.email).status_code == 401


def test_blocking_cancels_future_bookings_and_frees_the_rooms(
    client, seeded, admin_headers, student_user, student_headers, other_student_headers
):
    booking_id = _book(client, student_headers, seeded["B-204"])
    response = _block(client, admin_headers, student_user.id)
    assert response.get_json()["cancelled_bookings"] == 1
    assert db.session.get(Booking, booking_id).status == "cancelled"
    assert _book(client, other_student_headers, seeded["B-204"])


def test_cancellations_are_audited_with_the_admin_as_actor(
    client, seeded, admin_user, admin_headers, student_user, student_headers
):
    booking_id = _book(client, student_headers, seeded["B-204"])
    _block(client, admin_headers, student_user.id)
    record = client.get(AUDIT_LOG, headers=admin_headers).get_json()["records"][0]
    assert record["event_type"] == "BookingCancelled"
    assert record["actor_user_id"] == admin_user.id
    assert record["details"]["booking"]["id"] == booking_id


def test_unblocked_user_can_log_in_again(client, admin_headers, student_user):
    _block(client, admin_headers, student_user.id)
    response = _block(client, admin_headers, student_user.id, active=True)
    assert response.status_code == 200
    assert response.get_json()["user"]["is_active"] is True
    assert _login(client, student_user.email).status_code == 200


def test_old_tokens_stay_dead_after_unblocking(client, admin_headers, student_user, student_headers):
    _block(client, admin_headers, student_user.id)
    _block(client, admin_headers, student_user.id, active=True)
    # The user logs in again; a token stolen before the block must not come back to life.
    assert client.get(ME, headers=student_headers).status_code == 401


def test_blocking_twice_changes_nothing(client, admin_headers, student_user):
    _block(client, admin_headers, student_user.id)
    response = _block(client, admin_headers, student_user.id)
    assert response.status_code == 200
    assert response.get_json()["cancelled_bookings"] == 0


def test_admin_cannot_block_themselves(client, admin_user, admin_headers):
    assert _block(client, admin_headers, admin_user.id).status_code == 409
    assert client.get(ME, headers=admin_headers).status_code == 200


def test_deleted_account_cannot_be_brought_back(client, admin_headers, student_user, student_headers):
    client.delete(ME, json={"password": TEST_PASSWORD}, headers=student_headers)
    assert _block(client, admin_headers, student_user.id, active=True).status_code == 409


def test_unknown_user_is_404(client, admin_headers):
    assert _block(client, admin_headers, 9999).status_code == 404


def test_only_admins_can_block(client, student_user, teacher_headers, other_student_headers):
    assert _block(client, teacher_headers, student_user.id).status_code == 403
    assert _block(client, other_student_headers, student_user.id).status_code == 403
    assert client.patch(_active_url(student_user.id), json={"is_active": False}).status_code == 401


def test_is_active_must_be_a_real_boolean(client, admin_headers, student_user):
    for body in ({"is_active": "false"}, {"is_active": 0}, {}, {"is_active": False, "role": "admin"}):
        response = client.patch(_active_url(student_user.id), json=body, headers=admin_headers)
        assert response.status_code == 400, body
    db.session.refresh(student_user)
    assert student_user.is_active is True


# --- Listing ----------------------------------------------------------------------------------


def test_admin_lists_users_without_secrets(client, admin_headers, student_user):
    body = client.get(USERS, headers=admin_headers).get_json()
    assert body["count"] == 2
    assert {user["email"] for user in body["users"]} >= {student_user.email}
    for user in body["users"]:
        assert not {"password_hash", "token_version", "failed_login_count"} & set(user)


def test_users_can_be_filtered(client, make_user, admin_headers, admin_user):
    ali = make_user("student", email="ali.aliyev@ufaz.az", full_name="Ali Aliyev")
    make_user("teacher", email="leyla@ufaz.az", full_name="Leyla Mammadova")
    _block(client, admin_headers, ali.id)

    def emails(**query):
        users = client.get(USERS, query_string=query, headers=admin_headers).get_json()["users"]
        return [user["email"] for user in users]

    assert emails(q="ALIYEV") == ["ali.aliyev@ufaz.az"]
    assert emails(q="Mammad") == ["leyla@ufaz.az"]
    assert emails(role="teacher") == ["leyla@ufaz.az"]
    assert emails(active="false") == ["ali.aliyev@ufaz.az"]
    assert admin_user.email in emails(active="true")


def test_search_wildcards_are_taken_literally(client, make_user, admin_headers):
    make_user("student", email="a_b@ufaz.az")
    make_user("student", email="axb@ufaz.az")
    users = client.get(USERS, query_string={"q": "a_b"}, headers=admin_headers).get_json()["users"]
    assert [user["email"] for user in users] == ["a_b@ufaz.az"]
    assert client.get(USERS, query_string={"q": "%"}, headers=admin_headers).get_json()["count"] == 0


def test_users_are_paged(client, make_user, admin_headers):
    for _ in range(4):
        make_user("student")
    body = client.get(USERS, query_string={"limit": 2, "offset": 1}, headers=admin_headers).get_json()
    assert (body["count"], body["limit"], body["offset"], len(body["users"])) == (5, 2, 1, 2)


def test_list_filters_are_checked(client, admin_headers):
    for query in ({"role": "superuser"}, {"active": "maybe"}, {"q": "x" * 101}, {"limit": 0}):
        assert client.get(USERS, query_string=query, headers=admin_headers).status_code == 400, query


def test_only_admins_can_list_users(client, student_headers, teacher_headers):
    assert client.get(USERS).status_code == 401
    assert client.get(USERS, headers=student_headers).status_code == 403
    assert client.get(USERS, headers=teacher_headers).status_code == 403
