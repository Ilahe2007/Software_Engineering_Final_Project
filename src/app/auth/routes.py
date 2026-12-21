"""Register, log in, log out, change my password, delete my account; admins list, block and promote users."""
from flask import current_app, jsonify, request

from ..operations.validators import parse_page
from . import bp
from .decorators import current_user, login_required, role_required
from .rate_limit import rate_limited
from .service import AuthService
from .tokens import create_access_token
from .validators import (
    parse_user_filters,
    validate_account_deletion,
    validate_active_change,
    validate_login,
    validate_password_change,
    validate_registration,
    validate_role_change,
)

auth = AuthService()


def _token_response(user):
    config = current_app.config
    token = create_access_token(user, config["SECRET_KEY"], config["JWT_ACCESS_MINUTES"])
    return jsonify(
        access_token=token,
        token_type="Bearer",
        expires_in=config["JWT_ACCESS_MINUTES"] * 60,
        user=user.to_dict(),
    )


@bp.post("/register")
@rate_limited("register")
def register():
    """Create a student account or verify an optional admin registration password.
    ---
    tags: [Auth]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [email, password, full_name]
          properties:
            email: {type: string, format: email}
            password: {type: string, format: password}
            full_name: {type: string}
            admin_password: {type: string, format: password, description: "Leave empty for student registration."}
          example: {email: "ali@ufaz.az", password: "a-long-passphrase", full_name: "Ali Aliyev"}
    responses:
      201: {description: Student or verified administrator account created.}
      400: {description: Invalid data, weak password, or a field that is not allowed (e.g. role).}
      409: {description: An account with this email already exists.}
      429: {description: Too many registrations from this IP; see the Retry-After header.}
    """
    data = validate_registration(request.get_json(silent=True))
    user = auth.register(**data)
    return jsonify(user.to_dict()), 201


@bp.post("/login")
@rate_limited("login")
def login():
    """Log in and get an access token.
    ---
    tags: [Auth]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [email, password]
          example: {email: "ali@ufaz.az", password: "a-long-passphrase"}
    responses:
      200: {description: "The token. Send it as 'Authorization: Bearer <access_token>'."}
      401: {description: Wrong email or password (the same answer for both).}
      429: {description: "Too many failed logins (the account is locked for a while), or too many attempts from this IP (see Retry-After)."}
    """
    email, password = validate_login(request.get_json(silent=True))
    config = current_app.config
    user = auth.authenticate(email, password, config["MAX_FAILED_LOGINS"], config["LOCKOUT_MINUTES"])
    return _token_response(user)


@bp.get("/me")
@login_required
def me():
    """The logged-in user.
    ---
    tags: [Auth]
    security: [{Bearer: []}]
    responses:
      200: {description: The user.}
      401: {description: Not logged in, or the token is invalid or expired.}
    """
    return jsonify(current_user().to_dict())


@bp.delete("/me")
@login_required
def delete_account():
    """Delete my account. Needs my password.
    ---
    tags: [Auth]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [password]
          example: {password: "a-long-passphrase"}
    responses:
      204: {description: "Account deleted: every session ends, bookings that have not started are cancelled, the email and name are removed."}
      400: {description: The password is missing, or a field is not allowed.}
      401: {description: Not logged in.}
      403: {description: The password is incorrect.}
      409: {description: The only admin cannot delete their account.}
      429: {description: Too many wrong passwords; the account is locked for a while.}
    """
    password = validate_account_deletion(request.get_json(silent=True))
    config = current_app.config
    auth.delete_account(current_user(), password, config["MAX_FAILED_LOGINS"], config["LOCKOUT_MINUTES"])
    return "", 204


@bp.post("/logout")
@login_required
def logout():
    """Log out everywhere: every token issued so far stops working.
    ---
    tags: [Auth]
    security: [{Bearer: []}]
    responses:
      204: {description: Logged out.}
      401: {description: Not logged in.}
    """
    auth.logout(current_user())
    return "", 204


@bp.post("/password")
@rate_limited("password")
@login_required
def change_password():
    """Change my password. Every other session ends; this response carries a new token.
    ---
    tags: [Auth]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [current_password, new_password]
          example: {current_password: "a-long-passphrase", new_password: "another-long-passphrase"}
    responses:
      200: {description: "Password changed. Old tokens stop working; use the access_token in this response."}
      400: {description: The new password is weak, the same as the current one, or a field is missing or not allowed.}
      401: {description: Not logged in.}
      403: {description: The current password is incorrect.}
      429: {description: "Too many wrong passwords (the account is locked for a while), or too many attempts from this IP (see Retry-After)."}
    """
    user = current_user()
    current_password, new_password = validate_password_change(request.get_json(silent=True), user.email)
    config = current_app.config
    auth.change_password(
        user,
        current_password,
        new_password,
        config["MAX_FAILED_LOGINS"],
        config["LOCKOUT_MINUTES"],
    )
    return _token_response(user)


@bp.get("/users")
@role_required("admin")
def list_users():
    """List and search users (admin).
    ---
    tags: [Auth (admin)]
    security: [{Bearer: []}]
    parameters:
      - {name: q, in: query, type: string, description: Part of the email or name}
      - {name: role, in: query, type: string, enum: [student, teacher, admin]}
      - {name: active, in: query, type: string, enum: ["true", "false"]}
      - {name: limit, in: query, type: integer, default: 50}
      - {name: offset, in: query, type: integer, default: 0}
    responses:
      200: {description: "Matching users, oldest account first, and the total count."}
      400: {description: Invalid filter.}
      403: {description: Only admins can list users.}
    """
    filters = parse_user_filters(request.args)
    limit, offset = parse_page(request.args)
    total, users = auth.list_users(filters["text"], filters["role"], filters["active"], limit, offset)
    return jsonify(count=total, limit=limit, offset=offset, users=[user.to_dict() for user in users])


@bp.patch("/users/<int:user_id>/active")
@role_required("admin")
def set_user_active(user_id):
    """Block or unblock a user (admin).
    ---
    tags: [Auth (admin)]
    security: [{Bearer: []}]
    parameters:
      - {name: user_id, in: path, type: integer, required: true}
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [is_active]
          example: {is_active: false}
    responses:
      200: {description: "Done. Blocking ends every session of the user and cancels their bookings that have not started."}
      400: {description: is_active is not true or false.}
      403: {description: Only admins can block users.}
      404: {description: No user with this id.}
      409: {description: Admins cannot block themselves, and deleted accounts cannot be changed.}
    """
    active = validate_active_change(request.get_json(silent=True))
    user, cancelled = auth.set_active(current_user(), user_id, active)
    return jsonify(user=user.to_dict(), cancelled_bookings=len(cancelled))


@bp.patch("/users/<int:user_id>/role")
@role_required("admin")
def change_role(user_id):
    """Change a user's role (admin). The user has to log in again.
    ---
    tags: [Auth (admin)]
    security: [{Bearer: []}]
    parameters:
      - {name: user_id, in: path, type: integer, required: true}
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [role]
          example: {role: "teacher"}
    responses:
      200: {description: Role changed.}
      400: {description: Unknown role.}
      403: {description: Only admins can change roles.}
      404: {description: No user with this id.}
      409: {description: Admins cannot change their own role.}
    """
    role = validate_role_change(request.get_json(silent=True))
    user = auth.change_role(current_user(), user_id, role)
    return jsonify(user.to_dict())
