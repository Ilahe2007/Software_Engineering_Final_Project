# Security: authentication, authorization and bookings (Part B)

How login, roles and bookings are protected, which attacks were considered,
and which test proves each protection. Code: `src/app/auth/`, `src/app/bookings/`.

## How login works

1. `POST /api/v1/auth/register` defaults to `student`. A valid optional admin registration secret creates an `admin`.
2. `POST /api/v1/auth/login` checks the password and returns a token (JWT, HS256,
   signed with `SECRET_KEY`, valid for `JWT_ACCESS_MINUTES`, 60 by default).
3. The client sends `Authorization: Bearer <token>` on every protected request.
4. `@login_required` / `@role_required("admin")` verify the signature and expiry, load
   the user **from the database**, and refuse the token if the user is gone, deactivated,
   or if the token is older than the user's last logout, password change or role change
   (`token_version`).

Users change their own password with `POST /api/v1/auth/password` (current and new
password). Every other session ends, and the response carries a new token.

Users delete their own account with `DELETE /api/v1/auth/me` and their password.
The row is kept, because past bookings and the audit log point to it, but it is
deactivated, the email and name are replaced (the email can be registered again),
the password hash is replaced with one nobody knows, and every session ends.
Bookings that have not started yet are cancelled in the same commit, so the rooms
become free; each cancellation goes to the audit log. The only admin cannot delete
their account.

The server supports `flask create-admin` without enabling public admin registration.
When configured, `ADMIN_REGISTRATION_PASSWORD` authorizes unlimited admin sign-ups
subject to the registration rate limit. Keep it private and unset it when no longer needed.
Changing the secret does not revoke existing admin roles.
Admins promote other users with `PATCH /api/v1/auth/users/<id>/role`, and block or
unblock them with `PATCH /api/v1/auth/users/<id>/active`. Blocking ends every session at
once and cancels the user's bookings that have not started; each cancellation is audited
with the admin as the actor. Unblocking lets the user log in again, but tokens issued
before the block stay invalid. Admins cannot block themselves, and accounts deleted by
their owners cannot be brought back.

## Threat model (STRIDE)

| Threat                     | Example attack                                                                              | Protection                                                                                                                                                         | Test                                                                                                                              |
| -------------------------- | ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------- |
| **S**poofing               | Guess a password by trying many                                                             | Account locked for 15 min after 5 wrong passwords in a row (429)                                                                                                   | `test_account_is_locked_after_too_many_wrong_passwords`                                                                           |
| Spoofing                   | Try one common password against many accounts, or create accounts in bulk                   | Per-IP limits on `/login`, `/register` and `/password` (429 with `Retry-After`); behind the website the visitor's IP is used only with the shared `X-Proxy-Secret` | `test_the_fourth_login_from_one_ip_gets_429_with_retry_after`, `test_a_wrong_proxy_secret_cannot_pick_the_counted_ip`             |
| Spoofing                   | Find out which emails have an account                                                       | Same 401 message for unknown email and wrong password; a dummy hash check keeps the response time the same                                                         | `test_wrong_password_and_unknown_email_get_the_same_answer`                                                                       |
| Spoofing                   | Forge a token                                                                               | HS256 signature, key ≥ 32 bytes enforced in production                                                                                                             | `test_token_signed_with_another_key_is_refused`, `test_production_refuses_a_short_secret_key`                                     |
| Spoofing                   | Token with `"alg": "none"` (no signature)                                                   | Algorithm list fixed to `HS256` when decoding                                                                                                                      | `test_unsigned_alg_none_token_is_refused`                                                                                         |
| Spoofing                   | Reuse a stolen token after logout                                                           | Logout raises `token_version`; older tokens are refused                                                                                                            | `test_logout_invalidates_existing_tokens`                                                                                         |
| Spoofing                   | With a stolen token, change the password and take over the account                          | The current password is required; wrong answers count toward the same lockout as `/login`                                                                          | `test_wrong_current_password_changes_nothing`, `test_wrong_current_passwords_count_toward_the_lockout`                            |
| Spoofing                   | Keep using a leaked token after the password is changed                                     | A password change raises `token_version`; every older token is refused                                                                                             | `test_every_old_session_ends`                                                                                                     |
| Spoofing                   | With a stolen token, delete the victim's account                                            | The password is required; wrong answers count toward the same lockout as `/login`                                                                                  | `test_wrong_password_deletes_nothing`, `test_wrong_passwords_count_toward_the_lockout`                                            |
| **T**ampering              | Book in another user's name, or set `status`                                                | Unknown fields are rejected (no mass assignment); `user_id` comes from the token                                                                                   | `test_cannot_book_in_someone_elses_name`                                                                                          |
| Tampering                  | SQL injection                                                                               | Every query goes through SQLAlchemy with bound parameters, only in `repositories/`                                                                                 | (by design; bandit runs in CI)                                                                                                    |
| **R**epudiation            | "I never cancelled that booking"                                                            | Bookings are cancelled, not deleted (`cancelled_at`); logins, lockouts, role changes and 403s are logged                                                           | —                                                                                                                                 |
| **I**nformation disclosure | Read the password database                                                                  | Only salted scrypt hashes are stored                                                                                                                               | `test_password_is_stored_only_as_a_salted_hash`                                                                                   |
| Information disclosure     | Personal data left behind after an account is deleted                                       | Email and name are replaced; only the id stays, for the booking history and audit log                                                                              | `test_personal_data_is_removed`                                                                                                   |
| Information disclosure     | Look at or change other users' bookings by changing the id (IDOR / BOLA)                    | Not the owner (and not admin) → 404, the same as "does not exist"                                                                                                  | `test_cannot_cancel_someone_elses_booking`, `test_cannot_change_someone_elses_booking`                                            |
| Information disclosure     | Tokens kept in browser or proxy caches                                                      | `Cache-Control: no-store` on every `/api/` response                                                                                                                | `test_api_responses_carry_security_headers`                                                                                       |
| **D**enial of service      | Send a 10 MB password to make hashing slow                                                  | Passwords limited to 128 characters                                                                                                                                | `test_register_refuses_a_huge_password`                                                                                           |
| Denial of service          | Two people book the same room at the same moment                                            | Room row locked (`SELECT ... FOR UPDATE`) and overlap rechecked inside one transaction                                                                             | `test_room_is_locked_before_the_overlap_check`, `test_only_one_of_two_simultaneous_bookings_is_confirmed` (real PostgreSQL in CI) |
| Tampering                  | Move a booking onto a taken slot, or past the checks, by changing it instead of creating it | A change goes through the same chain of checks and room lock as a new booking; only the booking's own old slot is ignored                                          | `test_cannot_move_onto_someone_elses_booking`, `test_the_new_version_passes_the_same_checks_as_a_new_booking`                     |
| **E**levation of privilege | Register with `"role": "admin"`                                                             | Reject client roles and check the configured registration secret on the server                                                                                     | `test_register_cannot_choose_the_admin_role`, `test_admin_registration_requires_configured_secret`                                |
| Elevation of privilege     | Student calls an admin endpoint                                                             | `@role_required("admin")`; the role is read from the database, not from the token                                                                                  | `test_create_room_needs_admin`, `test_student_cannot_change_roles`                                                                |
| Denial of service          | The only admin deletes their account and nobody can manage the system                       | Refused with 409 while no other active admin exists                                                                                                                | `test_the_only_admin_cannot_delete_their_account`                                                                                 |
| Spoofing                   | A compromised or abusive account keeps working until its tokens expire                      | An admin blocks it: every token is refused on the next request, and its future bookings are cancelled                                                              | `test_blocked_user_loses_every_session_and_cannot_log_in`, `test_old_tokens_stay_dead_after_unblocking`                           |
| Information disclosure     | A search with `%` or `_` matches far more users than asked for                              | LIKE wildcards in the search text are escaped; the list is admin only, paged, and `to_dict()` has no secrets                                                       | `test_search_wildcards_are_taken_literally`, `test_only_admins_can_list_users`                                                    |
| Elevation of privilege     | Keep admin rights after being demoted                                                       | Role change raises `token_version`; old tokens stop working                                                                                                        | `test_admin_can_promote_a_student_to_teacher`                                                                                     |
| Elevation of privilege     | The old `X-User-Role: admin` development header                                             | Removed completely                                                                                                                                                 | `test_the_old_dev_role_header_no_longer_gives_admin_rights`                                                                       |

## OWASP mapping

| OWASP                                                 | Where it is handled                                                                                                           |
| ----------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| A01 Broken Access Control / API1 BOLA / API5 BFLA     | `auth/decorators.py`, ownership check in `bookings/service.py`                                                                |
| A02 Cryptographic Failures                            | scrypt password hashes, HS256 with a ≥ 32-byte key, HSTS in production                                                        |
| A03 Injection                                         | SQLAlchemy only, inside `repositories/`                                                                                       |
| A04 Insecure Design                                   | Chain of checks + row lock against double booking (`bookings/checks.py`)                                                      |
| A05 Security Misconfiguration                         | Production refuses to start without `DATABASE_URL` or with a weak `SECRET_KEY`; security headers (`auth/security_headers.py`) |
| A06 Vulnerable Components                             | `pip-audit` in CI                                                                                                             |
| A07 Identification and Authentication Failures / API2 | Password rules, lockout, generic login errors, token expiry and revocation                                                    |
| A09 Logging and Monitoring Failures                   | Security events logged with `current_app.logger` (never passwords or tokens)                                                  |
| API3 Broken Object Property Level Authorization       | Unknown request fields refused; `to_dict()` never returns `password_hash`                                                     |

## CI security checks (PW#4)

`.github/workflows/ci.yml` runs on every pull request:

- **ruff**: style and likely bugs.
- **bandit**: security lint of `src/` (fails on medium or high findings).
- **pip-audit**: known vulnerabilities in `requirements.txt`.
- **pytest + coverage**: fails under 85 %.
- **gitleaks**: committed passwords, keys and tokens, in the whole history.
- **frontend**: eslint, TypeScript type check and a production build of `frontend/`, with
  dependencies installed exactly from `package-lock.json` (`npm ci`).

## Known limits

- **Locked accounts answer 429**, so someone who triggers the lock learns that the email
  exists. Accepted: the alternative (a silent 401) would confuse real users.
- **The row lock only works on PostgreSQL.** SQLite (development and most tests) ignores
  `FOR UPDATE`. The race itself is tested on a real PostgreSQL in CI
  (`tests/test_booking_race_postgres.py`), next to a control test that shows the double
  booking happening once the lock is removed.
- **There is no refresh token.** After `JWT_ACCESS_MINUTES` the user logs in again.
- **The per-IP counters live in the app's memory.** They are correct with the single
  gunicorn worker process in the Dockerfile, are reset by a restart, and would be kept
  separately by each process if more workers were added (a shared store such as Redis
  would be needed then).
- **The visitor's IP from the website relies on the hosting proxy.** The frontend server
  reads `x-real-ip` or the last `x-forwarded-for` entry, which the proxy sets. Its calls to
  the API must use `https://`, so `FLASK_PROXY_SECRET` is never sent in clear text. A leaked
  secret only lets someone choose which IP is counted; it gives no access to data.
- **On Render the caller's IP comes from `X-Forwarded-For`.** With `TRUSTED_PROXY_HOPS=1`
  only the last entry, added by Render's proxy, is used; entries a client sends itself are
  ignored. If Render ever added a second proxy hop, callers would share counters until the
  value is raised.
- **Users behind one shared IP** (for example the university network) share one counter.
  The login limit is set high enough (10 per minute) for normal use.
