# Proposal: student → teacher meeting requests

From our sketch: a student picks a teacher, a date/time and writes a short
explanation; the teacher sees it in a mailbox and accepts or declines; the
student sees the answer.

## Who builds what

| Part | Work |
|------|------|
| **B** | Add a third role, `teacher` (we only have user/admin today) |
| **E** (owner) | `meetings` module: model, endpoints, State pattern, events |
| **A** | Optional: teacher free/busy times through the availability Facade, so students only pick times when the teacher has no lecture |

## Endpoints

| Method | Path | Who | What |
|--------|------|-----|------|
| GET | `/api/v1/teachers` | student | List teachers to choose from |
| POST | `/api/v1/meetings` | student | `{teacher_id, start, end, message}` (message ≤ 300 chars) |
| GET | `/api/v1/meetings/me` | student | My requests and their answers |
| GET | `/api/v1/meetings/inbox` | teacher | Requests sent to me (the mailbox) |
| POST | `/api/v1/meetings/{id}/accept` | teacher | Optional `{reply}` |
| POST | `/api/v1/meetings/{id}/decline` | teacher | Optional `{reply}` |
| POST | `/api/v1/meetings/{id}/cancel` | student | Only while still pending |

## Design patterns it adds

- **State**: a request is `Pending`, `Accepted`, `Declined`, `Cancelled` or
  `Expired`. Each state is a small class that says which actions are allowed
  (e.g. you cannot accept a cancelled request). A new pattern for our grade.
- **Observer** (reuses E's event system): `MeetingRequested` → notification in
  the teacher's inbox; `MeetingAnswered` → notification for the student.

## Rules to test

- Only students can send, only the addressed teacher can answer.
- The time must be in the future and inside opening hours.
- A pending request that the teacher never answers becomes `Expired` after its start time.
- A student cannot send two pending requests to the same teacher for overlapping times.
