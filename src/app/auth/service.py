"""Registration, login with brute-force protection, logout, password and role changes,
account deletion, and blocking users (admin)."""
import secrets
from datetime import datetime, timedelta

from flask import current_app
from werkzeug.exceptions import Conflict, Forbidden, NotFound, TooManyRequests, Unauthorized
from werkzeug.security import check_password_hash, generate_password_hash

from ..bookings.service import publish_booking_event
from ..errors import ValidationError
from ..models import User
from ..repositories import BookingRepository, UserRepository

# The same message for "no such email" and "wrong password", so the login form
# cannot be used to find out which emails have an account.
LOGIN_FAILED = "Invalid email or password."
ACCOUNT_LOCKED = "Too many failed logins. Try again later."
WRONG_CURRENT_PASSWORD = "The current password is incorrect."
LAST_ADMIN = "The only admin cannot delete their account. Make another user admin first."
DELETED_NAME = "Deleted user"
DELETED_EMAIL_DOMAIN = "@deleted.invalid"

# Checked when the email is unknown, so that answer takes as long as a real
# password check. Otherwise response times would reveal which emails exist.
_DUMMY_PASSWORD_HASH = generate_password_hash("not-a-real-password-only-for-timing")


class AuthService:
    def __init__(self, users=None, bookings=None):
        self._users = users or UserRepository()
        self._bookings = bookings or BookingRepository()

    def register(self, email, password, full_name, role="student", *, admin_password=""):
        """Public signup defaults to student. The trusted CLI supplies role directly."""
        if admin_password:
            expected = current_app.config["ADMIN_REGISTRATION_PASSWORD"]
            if not expected or not secrets.compare_digest(admin_password.encode(), expected.encode()):
                raise ValidationError({"admin_password": "Incorrect admin password."})
            role = "admin"
        if self._users.get_by_email(email):
            raise Conflict("An account with this email already exists.")
        user = User(
            email=email,
            full_name=full_name,
            password_hash=generate_password_hash(password),
            role=role,
        )
        return self._users.add(user)

    def authenticate(self, email, password, max_failed, lockout_minutes):
        user = self._users.get_by_email(email)
        now = datetime.now()

        if user is None:
            check_password_hash(_DUMMY_PASSWORD_HASH, password)
            raise Unauthorized(LOGIN_FAILED)

        # Checked before the password, so a locked account cannot keep being guessed.
        if user.locked_until and user.locked_until > now:
            raise TooManyRequests(ACCOUNT_LOCKED)

        if not check_password_hash(user.password_hash, password):
            self._record_failure(user, now, max_failed, lockout_minutes)
            raise Unauthorized(LOGIN_FAILED)

        if not user.is_active:
            current_app.logger.warning("Login refused: user_id=%s is deactivated", user.id)
            raise Unauthorized(LOGIN_FAILED)

        user.failed_login_count = 0
        user.locked_until = None
        self._users.save()
        current_app.logger.info("Login succeeded: user_id=%s", user.id)
        return user

    def _record_failure(self, user, now, max_failed, lockout_minutes):
        user.failed_login_count += 1
        current_app.logger.warning(
            "Wrong password: user_id=%s attempt=%s", user.id, user.failed_login_count
        )
        if user.failed_login_count >= max_failed:
            user.locked_until = now + timedelta(minutes=lockout_minutes)
            user.failed_login_count = 0
            current_app.logger.warning(
                "Account locked: user_id=%s until=%s", user.id, user.locked_until.isoformat(timespec="minutes")
            )
        self._users.save()

    def _confirm_password(self, user, password, now, max_failed, lockout_minutes):
        """For actions a logged-in user must confirm with the password (password change, account deletion).

        Someone holding a stolen token must not be able to guess the password here
        instead of at /login, so wrong answers count toward the same lockout.
        """
        if user.locked_until and user.locked_until > now:
            raise TooManyRequests(ACCOUNT_LOCKED)
        if not check_password_hash(user.password_hash, password):
            self._record_failure(user, now, max_failed, lockout_minutes)
            raise Forbidden(WRONG_CURRENT_PASSWORD)

    def change_password(self, user, current_password, new_password, max_failed, lockout_minutes):
        now = datetime.now()
        self._confirm_password(user, current_password, now, max_failed, lockout_minutes)

        user.password_hash = generate_password_hash(new_password)
        user.failed_login_count = 0
        user.locked_until = None
        # Every session, on every device, ends: if the old password leaked, so may have its tokens.
        user.token_version += 1
        self._users.save()
        current_app.logger.warning("Password changed: user_id=%s", user.id)
        return user

    def delete_account(self, user, password, max_failed, lockout_minutes):
        """Soft delete: the row stays, because past bookings and the audit log point to it.

        The account is deactivated and its email and name are replaced, so no personal data
        is left and the email can be registered again. Bookings that have not started yet are
        cancelled, so the rooms become free. Everything is saved in one commit.
        """
        now = datetime.now()
        self._confirm_password(user, password, now, max_failed, lockout_minutes)
        if user.role == "admin" and self._users.count_active_admins() <= 1:
            raise Conflict(LAST_ADMIN)

        cancelled = self._cancel_future_bookings(user, now)
        user.email = f"deleted-user-{user.id}{DELETED_EMAIL_DOMAIN}"
        user.full_name = DELETED_NAME
        # A random password nobody knows, so the account can never be logged into again.
        user.password_hash = generate_password_hash(secrets.token_urlsafe(32))
        user.is_active = False
        user.failed_login_count = 0
        user.locked_until = None
        user.token_version += 1
        self._users.save()
        current_app.logger.warning("Account deleted: user_id=%s cancelled_bookings=%s", user.id, len(cancelled))

        self._publish_cancellations(cancelled, user.id)
        return cancelled

    def _cancel_future_bookings(self, user, now):
        """Mark the user's bookings that have not started as cancelled. Saved by the caller's commit."""
        cancelled = self._bookings.future_confirmed_for_user(user.id, now)
        for booking in cancelled:
            booking.status = "cancelled"
            booking.cancelled_at = now
        return cancelled

    @staticmethod
    def _publish_cancellations(bookings, actor_user_id):
        for booking in bookings:
            publish_booking_event("BookingCancelled", booking, actor_user_id)

    def list_users(self, text, role, active, limit, offset):
        return self._users.search(text, role, active, limit, offset)

    def set_active(self, admin, user_id, active):
        """Block (active=False) or unblock a user. Returns (user, cancelled bookings).

        Blocking ends every session at once and cancels the user's bookings that have not
        started, so the rooms do not stay taken. Unblocking lets the user log in again;
        cancelled bookings stay cancelled.
        """
        if user_id == admin.id:
            # Stops an admin from locking themselves out by accident.
            raise Conflict("You cannot block or unblock yourself.")
        user = self._users.get(user_id)
        if user is None:
            raise NotFound(f"User {user_id} not found.")
        if user.email.endswith(DELETED_EMAIL_DOMAIN):
            raise Conflict("This account was deleted by its owner and cannot be changed.")
        if user.is_active == active:
            return user, []

        now = datetime.now()
        cancelled = []
        if active:
            user.is_active = True
            user.failed_login_count = 0
            user.locked_until = None
        else:
            cancelled = self._cancel_future_bookings(user, now)
            user.is_active = False
            user.token_version += 1
        self._users.save()
        current_app.logger.warning(
            "User %s: user_id=%s by admin_id=%s cancelled_bookings=%s",
            "unblocked" if active else "blocked", user.id, admin.id, len(cancelled),
        )
        self._publish_cancellations(cancelled, admin.id)
        return user, cancelled

    def logout(self, user):
        # Tokens are not stored, so they cannot be deleted. Raising the version
        # makes every token issued before now invalid, on every device.
        user.token_version += 1
        self._users.save()

    def change_role(self, admin, user_id, role):
        if user_id == admin.id:
            # Stops the last admin from locking everyone out of the admin panel by accident.
            raise Conflict("You cannot change your own role.")
        user = self._users.get(user_id)
        if user is None:
            raise NotFound(f"User {user_id} not found.")
        old_role = user.role
        user.role = role
        # The user's old tokens stop working, so the new role applies from their next login.
        user.token_version += 1
        self._users.save()
        current_app.logger.warning(
            "Role changed: user_id=%s %s -> %s by admin_id=%s", user.id, old_role, role, admin.id
        )
        return user
