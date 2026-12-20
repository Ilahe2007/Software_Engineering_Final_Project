# UniSpace deployment and incident report

## Public service verified on 20 December 2026

The [API](https://unispace-api-oeou.onrender.com/) runs in Frankfurt with
Render PostgreSQL 16. The [Render dashboard](https://dashboard.render.com/web/srv-dcbf1j61egvs73f3ugp0)
showed these successful releases. Dashboard links require workspace access.

| Release  | Git revision                                                                                                               | Render deployment                                                                                                      |
| -------- | -------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Live     | [f1ad17b](https://github.com/Ilahe2007/Software_Engineering_Final_Project/commit/f1ad17bccc80a851257c2235db1a52b3a58338f3) | [dep-dcj6p8k9v7es73cch25g](https://dashboard.render.com/web/srv-dcbf1j61egvs73f3ugp0/deploys/dep-dcj6p8k9v7es73cch25g) |
| Previous | [65f695c](https://github.com/Ilahe2007/Software_Engineering_Final_Project/commit/65f695c6a69ae4420fb2df84fb19c0baad1cf9f0) | [dep-dcj6k03ncjis739aikm0](https://dashboard.render.com/web/srv-dcbf1j61egvs73f3ugp0/deploys/dep-dcj6k03ncjis739aikm0) |

At 10:56:49 UTC an external [health check](https://unispace-api-oeou.onrender.com/health)
returned HTTP 200 and `{"database":"ok","status":"ok"}`, request ID
`8449604c5d7f49cebb85b87a656d1088`. An earlier independent probe appears
in the [Render application logs](https://dashboard.render.com/web/srv-dcbf1j61egvs73f3ugp0/logs).

```text
[2026-12-20 10:52:30,327] INFO in request_logging: {"request_id": "693f8d9e3c0545efb51114f59c335efc", "method": "GET", "route": "/health", "status": 200, "duration_ms": 2.85}
```

## Public incident, 15–17 December 2026

The existing [UniSpace API monitor](https://dashboard.uptimerobot.com/monitors/804943557)
checks the API root every five minutes. It reported **Up** and 100% uptime in
the preceding 24 hours on 20 December. The root only tests reachability.
The separate `/health` route queries PostgreSQL.

[UptimeRobot incident 391009626642098631](https://dashboard.uptimerobot.com/incidents/391009626642098631)
records these times in Baku time (UTC+4).

| Date and time   | Observation                                      |
| --------------- | ------------------------------------------------ |
| 15 Dec 03:32:39 | UptimeRobot confirmed HTTP 502 Bad Gateway.      |
| 15 Dec 03:32:41 | The outage email was marked sent successfully.   |
| 17 Dec 00:43:41 | UptimeRobot marked the incident resolved.        |
| 17 Dec 00:43:43 | The recovery email was marked sent successfully. |

The observed interruption lasted 45 hours, 11 minutes and 2 seconds. The
[Render events](https://dashboard.render.com/web/srv-dcbf1j61egvs73f3ugp0/events)
show no release or rollback matching the recovery time. The gateway status
alone does not establish the underlying cause. The later health logs confirm
service availability on 20 December only.

## Isolated database drill — 20 December 2026

### Scope and outcome

An isolated Docker Compose project (`unispace_qa_1220`) ran the Next.js frontend,
Gunicorn API and PostgreSQL 16 on loopback. The source was the working tree on
`feature/demo-schedule-qa` based on `f1ad17bccc80a851257c2235db1a52b3a58338f3`.

Stopping PostgreSQL left the API process running. Its database probe failed and
the local HTTP client flagged a 503. Restarting PostgreSQL restored the endpoint.
Eight seconds elapsed between the first observed failure and first observed
recovery. No application rollback was needed for this database interruption.

### Evidence

Times are UTC from the API's HTTP Date header. Requests used
`http://127.0.0.1:15291/health`.

| Time     | HTTP | Database                 | X-Request-ID                       |
| -------- | ---- | ------------------------ | ---------------------------------- |
| 10:51:41 | 200  | ok                       | `a71a1f2efd1d4f54aea57776eb6b9774` |
| 10:51:44 | 503  | unreachable              | `c438182ced1a40e2a1c1a42967327dcc` |
| 10:51:51 | 503  | unreachable              | `1668842fb23147d0b1d4bb36550f2781` |
| 10:51:52 | 200  | ok                       | `87b42329c9544d828b4af2778617d4aa` |
| 10:51:57 | 200  | ok after API replacement | `1cdc647ae6454174bc466a51229f463d` |

The following two records came from the API container's request log.

```jsonl
{"request_id":"1668842fb23147d0b1d4bb36550f2781","method":"GET","route":"/health","status":503,"duration_ms":4.25}
{"request_id":"87b42329c9544d828b4af2778617d4aa","method":"GET","route":"/health","status":200,"duration_ms":17.62}
```

### Persistence

The API container changed from `569493594bcf` to `f4e4af77fa50` using the
same image and PostgreSQL volume. A disposable student logged in before and
after replacement. Both calls to `/api/v1/auth/me` returned account ID 1.
Account cleanup returned HTTP 204. The frontend returned HTTP 200 on
`/login` before the drill and `/rooms` after recovery.

| Component | Local image digest                                                        |
| --------- | ------------------------------------------------------------------------- |
| API       | `sha256:538049aae5ab9116bbeb80ade2e0452a32f489aeb5db7ed15e58220474299593` |
| Frontend  | `sha256:05ccd6bb934b15e360e57da650feb7a89a28c151c4f0e1ebdefb2b02e66389d7` |

### Local configuration rollback

A separate Gunicorn instance used the same API image and an already migrated
QA database. Each row records a fresh container at `127.0.0.1:15292/health`.
Pointing `DATABASE_URL` at a closed loopback port caused the health check
to fail. Restoring the previous connection string recovered the service.
Starting Gunicorn directly isolated the runtime check from startup migrations.

| UTC      | Container      | Configuration        | HTTP | X-Request-ID                       |
| -------- | -------------- | -------------------- | ---- | ---------------------------------- |
| 11:01:04 | `623a931d7045` | QA database          | 200  | `3a152767071c4a9ab7729c685f53aa96` |
| 11:01:07 | `e7141254eae6` | Unreachable database | 503  | `b32b4c0ffd8c4793a352f5cd839097fe` |
| 11:01:10 | `d3d5d58d16cb` | QA database restored | 200  | `b9d58e84f85e40f785963129e42a5a7f` |

## Cloud evidence still outstanding

The public frontend, persistence across a Render redeploy, an external
`/health` alert and a Render rollback still need live verification.
No new outage was triggered on the shared API.
