# NEMSU Smart Classroom Occupancy and Maintenance Monitor

A Streamlit application for monitoring NEMSU campus rooms, viewing and managing
class schedules, reporting maintenance problems, and tracking repair progress.
Room, schedule, user, and maintenance records are stored in SQLite.

## Campus plan

Keep `campus plan.jpeg` beside `app.py`. The interactive campus map uses the
provided plan as its background and places selectable room markers over the
buildings. Building outlines, colors, room counts, and marker positions follow
the plan. The catalog includes six Forestry rooms across both green buildings;
Rooms 301-303, ComLab, Library, and E-Library in the blue building; two GEC
rooms; three Education rooms; three New Building rooms; three Engineering
rooms, three Engineering laboratories, and four student sheds; the Main Gym;
and three BTVTED rooms. Room names and marker positions are synchronized when
the app starts, while existing schedules and maintenance history are retained.

## Requirements and setup

- Python 3.10 or newer
- The files in this repository, including `campus plan.jpeg`

From the project directory:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
streamlit run app.py
```

On first launch the application creates `classroom_monitor.db` beside `app.py`
and initializes the campus rooms and demo accounts. Set `NEMSU_DB_PATH` to use
a different SQLite file. The database is local and is not reset when the app
restarts.

## Demo accounts

| Role | Username | Password |
| --- | --- | --- |
| Administrator | `Admin` | `12345` |
| Faculty | `faculty` | `Faculty123!` |
| Maintenance Personnel | `maintenance` | `Maintenance123!` |

Passwords are stored as salted PBKDF2 hashes. Change demo passwords before
using the application with real campus data.

## Features

- **Dashboard:** live room-status counts, today's schedule, and maintenance
  queue.
- **Campus map:** select a classroom marker to view availability, its current
  or next class, instructor, and open maintenance reports. Green indicates
  available, red occupied, yellow reserved, and gray under maintenance.
- **Scheduling:** administrators can create and remove schedules. Overlapping
  bookings are rejected for both rooms and instructors. A schedule is specific
  to its selected date.
- **Maintenance:** faculty can submit a room problem; maintenance personnel
  can assign and update repair progress. Administrators can do both.
- **Analytics:** room-status, scheduled-hours, and maintenance charts.
- **Room administration:** administrators can add rooms to campus buildings
  and remove rooms that have no schedule or maintenance history.

Room status is calculated from the current local date and time. An unresolved
maintenance report takes precedence over a class schedule. Otherwise a class
in progress is occupied, the next class later today is reserved, and a room
with no active or upcoming class is available.

## Tests

```bash
python -m unittest discover -s tests
```
