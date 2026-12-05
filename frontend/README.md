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

Open [Sign In](http://localhost:3000/sign-in) or [Sign Up](http://localhost:3000/register).
The Next.js server connects to Flask at `http://127.0.0.1:5000` by default. Set
`FLASK_API_ORIGIN` in `.env.local` to point to a different Flask instance.

To preserve a booking selection, pass the frontend destination as the `next`
query parameter. For example, a room page can link to sign-in with
`next=/rooms/42/book?date=2026-12-10&start=10:00&end=11:00` encoded as one query
value. Sign In and Sign Up keep that value across both screens. Successful
sign-in without a return path opens the session confirmation page.

```powershell
npm run lint
npm run typecheck
npm run build
```
