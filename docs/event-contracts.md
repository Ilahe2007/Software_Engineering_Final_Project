# Part E: domain event contracts

This document defines the Milestone 1 contracts for Teymur's event and operations work. The initial events are emitted inside the Flask application; they are not a public API or a promise of a durable message broker.

## Event catalog

| Event | Meaning | Initial source |
|---|---|---|
| `BookingCreated` | A booking was successfully persisted as confirmed. | Booking creation service |
| `BookingCancelled` | A confirmed booking was successfully changed to cancelled. | Booking cancellation service |
| `SchedulePublished` | An administrator successfully published an academic schedule. | Schedule publishing service (to be integrated when available) |

Names are stable, past-tense domain event names. Payloads contain identifiers and domain facts, not ORM objects, passwords, access tokens, or rendered notification text.
