# Part E: domain event contracts

This document defines the Milestone 1 contracts for Teymur's event and operations work. The initial events are emitted inside the Flask application; they are not a public API or a promise of a durable message broker.

## Event catalog

| Event | Meaning | Initial source |
|---|---|---|
| `BookingCreated` | A booking was successfully persisted as confirmed. | Booking creation service |
| `BookingCancelled` | A confirmed booking was successfully changed to cancelled. | Booking cancellation service |
| `SchedulePublished` | An administrator successfully published an academic schedule. | Schedule publishing service (to be integrated when available) |

Names are stable, past-tense domain event names. Payloads contain identifiers and domain facts, not ORM objects, passwords, access tokens, or rendered notification text.

## Shared envelope and delivery rules

Each event has `event_id` (UUID), `event_type` (one of the names above), `occurred_at` (UTC RFC 3339 timestamp), and `actor_user_id` (the authenticated user who caused the change). Generate `event_id` once for that event so consumers can recognize duplicate delivery.

Booking `start` and `end` values remain local university wall-clock times, matching the API convention in `CONTRIBUTING.md`; `occurred_at` is UTC and represents when the committed change happened. Do not put ORM objects, passwords, tokens, or rendered notification text in event data.

Publish only after the database transaction commits. A validation failure or rolled-back transaction produces no event. Listener failures are logged and must not make an already committed operation appear to have failed to the caller. This milestone uses in-process dispatch; durable retries and an outbox are out of scope unless the team later adds a broker.

## Payload fields

### `BookingCreated`

Required payload: `booking` with `id`, `user_id`, `room_id`, `title`, `attendees`, `start`, and `end`. Values reflect the committed booking. `user_id` is the owner and is kept distinct from `actor_user_id` for a future create-on-behalf-of flow.

### `BookingCancelled`

Required payload: `booking` with `id`, `user_id`, `room_id`, `title`, `start`, and `end`. It represents the committed transition to `cancelled`; emit once for a successful transition from `confirmed`. An admin can be the actor while `user_id` remains the booking owner.

### `SchedulePublished`

Required payload: `schedule` with `id` and `assignment_count`. Include a stable `version` only if the schedule implementation has one. Do not include the full assignment list; consumers can retrieve the published schedule through its owning service.

## Initial consumer intent and integration boundary

- Notifications: booking events notify the booking owner. The schedule publication audience must be confirmed by the schedule owner before implementation.
- Audit log: record all three event types with event time and actor, plus enough event-specific facts to explain the change without storing secrets.

`Booking` already has the fields needed for its event payload. The current repository does not yet contain schedule persistence or publishing code, so map `schedule.id`, optional versioning, and the notification audience to that implementation before wiring its publisher.

## Publisher integration points

- Booking creation: `BookingService.create()` saves through `BookingRepository.add()`, which commits before returning. Build and dispatch `BookingCreated` only after that call succeeds.
- Booking cancellation: `BookingRepository.cancel()` commits only if it changes a confirmed booking to cancelled. `BookingService.cancel()` dispatches `BookingCancelled` after that commit. The booking owner (`booking.user_id`) and the actor (`user.id`) can differ.
- Schedule publication: integrate at the schedule service's successful commit boundary. No schedule publishing service or endpoint is present in this checkout yet; the schedule owner must provide the integration point and confirm the fields before implementation.

## Contract acceptance checks

Milestone 1 is ready for implementation when the team agrees that:

1. The three event names, envelope fields, payload fields, timestamp conventions, and post-commit rule above are the shared contract.
2. Booking notifications go to the booking owner; the schedule notification audience is confirmed with the schedule owner.
3. Audit records capture the event type, `event_id`, `occurred_at`, actor, and the event's entity identifiers without credentials or tokens.
4. Booking event generation happens only after commit; listener failure is logged, and duplicate delivery can be identified by `event_id`.
5. The schedule owner maps the proposed `schedule.id` and `assignment_count` to the eventual model before `SchedulePublished` is implemented.

These checks define the handoff to Milestone 2 (the Observer publisher/listener mechanism). They do not require implementing notifications, audit storage, endpoints, or deployment in this milestone.
