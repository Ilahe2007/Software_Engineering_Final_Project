# UniSpace frontend

Start the Flask API from the repository root.

```powershell
python src/run.py --dev
```

In a second terminal, install and start the Next.js app.

```powershell
cd frontend
npm ci
npm run dev
```

Open [Sign In](http://localhost:3000/login) or [Sign Up](http://localhost:3000/register).
The Next.js server connects to Flask at `http://127.0.0.1:5000` by default. Set
`FLASK_API_ORIGIN` in `.env.local` to point to a different Flask instance.
In production also set `FLASK_PROXY_SECRET` to the same value as on the Flask API
(at least 32 bytes). The server then passes each visitor's IP to Flask, so the
per-IP login limits count visitors one by one instead of this server as a whole.
`FLASK_API_ORIGIN` must use `https://` there, so the secret is not sent in clear text.

To preserve a booking selection, pass the frontend destination as the `next`
query parameter. For example, a room page can link to sign-in with
`next=/rooms/42/book?date=2026-12-10&start=10:00&end=11:00` encoded as one query
value. Sign In and Sign Up keep that value across both screens. Successful
sign-in without a return path opens Room Finder. Older /sign-in links redirect to /login.

My Bookings lets users reschedule or cancel upcoming bookings. My account
supports password changes and account deletion. Deletion requires the current
password and explicit confirmation.

Administrators can upload UTF-8 CSV or JSON files up to 5 MB from Academic
Import. Review skipped rows before generating a schedule. Enter the affected
teacher and student account IDs per activity to send publication notifications.
Empty recipient fields send no notifications for that activity.

```powershell
npm run lint
npm run typecheck
npm run build
```

After building, run the browser tests from the repository root with the backend
dependencies installed. Each test starts local servers with a fresh in-memory
database. The focused flows verify that a booking survives a page reload and
that an admin can import activities, generate a draft, move one activity and
publish the reviewed rooms. The longer regression test covers validation,
account management, notifications and responsive layouts.

```powershell
python -m pip install playwright==1.66.1
python -m playwright install chromium
python -m pytest frontend/tests/test_feedback.py -q
```
