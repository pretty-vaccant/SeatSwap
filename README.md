# SeatSwap (CabPool on Django)

A cab pooling site for BITS Pilani students and SU coordinators.

**Status:** data models and cab loading are in place. Student pages, the coordinator panel and deployment are in progress.

**Live link:** to be added.

## Setup

Needs [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/pretty-vaccant/SeatSwap.git
cd SeatSwap
uv sync
cp .env.example .env        # then fill in the values
uv run manage.py migrate
uv run manage.py createsuperuser
uv run manage.py runserver
```

Generate a secret key for `.env`:

```bash
uv run python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

### Google sign-in

1. In Google Cloud Console, create an OAuth client of type "Web application".
2. Add the redirect URI `http://127.0.0.1:8000/accounts/google/login/callback/`.
3. Put the client ID and secret in `.env` as `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`.

Only `@pilani.bits-pilani.ac.in` accounts are allowed.

### Making a coordinator

1. The person signs in once with Google.
2. In `/admin`, add a `Coordinator` row for their user.

Permissions through a "Coordinators" group will be added with the coordinator panel.

### Loading sample data

First add the destinations (Delhi, Jaipur) and time slots (Morning, Evening) in `/admin`. Then:

```bash
uv run manage.py load_cabs cabs.json
```

Each row looks like this:

```json
{"destination": "Delhi", "slot": "Morning", "date": "2026-12-29", "driver_name": "Ramesh", "seats": 4}
```

- Bad rows (unknown destination or slot, past date, fewer than 1 seat, empty driver name, missing field) are skipped with a message.
- A cab with the same destination, slot, date and driver name is not created again, so running the command twice is safe.
- Update the dates in `cabs.json` if they have passed.

## Schema

```mermaid
erDiagram
    USER ||--o| STUDENT : "is"
    USER ||--o| COORDINATOR : "is"
    STUDENT ||--o{ RIDEREQUEST : makes
    CAB |o--o{ RIDEREQUEST : carries
    DESTINATION ||--o{ CAB : "has"
    DESTINATION ||--o{ RIDEREQUEST : "has"
    TIMESLOT ||--o{ CAB : "has"
    TIMESLOT ||--o{ RIDEREQUEST : "has"

    STUDENT {
        string hostel
        string phone
        int admission_year
    }
    COORDINATOR {
        string phone
    }
    DESTINATION {
        string name
        decimal fare
    }
    TIMESLOT {
        string slot
        decimal excess_m
    }
    CAB {
        string driver_name
        date date
        int seats
        decimal final_fare
        bool is_dispatched
    }
    RIDEREQUEST {
        date date
        string status
        datetime timestamp
    }
```

## Design choices

- **Student and Coordinator** are separate tables linked one-to-one to Django's `User`, which already holds the name and email.
- **Destination and TimeSlot** are tables, so cabs and requests choose from a fixed list instead of free text.
- **Passengers** are not a list on the cab. Each `RideRequest` points to its cab, so there is one source of truth. Use `cab.requests.all()` for a cab's requests and `student.requests.all()` for a student's.
- **One Waiting request per trip** is enforced by the database with a conditional unique constraint on student, destination, date and slot.
- **One cab per driver per trip**, ignoring case.
- **Case handling:** "Delhi" and "delhi" count as the same destination (same for time slots). Admin input and the loader strip extra spaces, and the loader matches names ignoring case.
- **Past dates** are rejected by forms, the admin and the loader. A plain `save()` in code does not check this.
- **Index:** `RideRequest` is indexed on destination, date, slot and status, which is how the queue for a trip is looked up.

## Year and seniority

The admission year is read from the email (`f2026XXXX` means 2026). The academic year starts in August:

`study year = academic year - admission year + 1`

For example, a 2026 admission is in year 1 until July 2027.

**Past 5th year:** the queue ranks by admission year, earliest first, so students past 5th year come before 5th years. They have been on campus the longest.

## Deleting records

| Deleting | What happens |
|---|---|
| Destination or time slot | Blocked (`PROTECT`) while any cab or request uses it |
| Cab | Blocked (`PROTECT`) while any request points to it |
| Student | Their requests are deleted too (`CASCADE`) |
| User | Their Student or Coordinator row is deleted too (`CASCADE`) |

`PROTECT` keeps trip history from disappearing by accident. A student's own requests have no meaning without the student.

## Security

Secrets are kept in `.env`, which is not committed. `.env.example` lists the variable names. Database files are not committed.

## Tricky situations

**Same year, same second (planned):** the queue orders by admission year, then `timestamp`, then `id`, so the order is the same on every query. Editing the destination, date or slot will reset `timestamp`, because it means joining a different queue. The `id` stays the same.

**Deleting things:** a destination with waiting requests, or a dispatched cab with passengers, cannot be deleted (see above).

**Cancel after preview:** to be added.

**Editing a dispatched cab:** to be added.

**No cabs left:** to be added.

**10,000 requests:** to be added.

## To be added

- What happens at each step of the OAuth flow
- How concurrent dispatches are prevented from double-booking
- Deployment steps and how to get coordinator access on the live site
