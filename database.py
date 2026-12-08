import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from passwords import hash_password


IMAGE_WIDTH = 1416
IMAGE_HEIGHT = 1111
DB_PATH = os.environ.get(
    "NEMSU_DB_PATH", str(Path(__file__).with_name("classroom_monitor.db"))
)
MAINTENANCE_STATUSES = ("Open", "In Progress", "Resolved")
STUDENT_ROLE = "Student/Guest"
INSTRUCTOR_ROLE = "Instructor"
ADMIN_ROLE = "Admin/Registrar"
MAINTENANCE_ROLE = "Maintenance Personnel"
USER_ROLES = (STUDENT_ROLE, INSTRUCTOR_ROLE, ADMIN_ROLE, MAINTENANCE_ROLE)
ROLE_MANAGERS = (ADMIN_ROLE, MAINTENANCE_ROLE)

# Coordinates are pixels in campus plan.jpeg, with the origin at its upper-left.
BUILDINGS = [
    {
        "code": "FA",
        "name": "Forestry Building A",
        "color": "#79bd55",
        "bounds": (48, 50, 300, 127),
        "rooms": [
            ("FA-101", "Room 1", "Classroom", 88, 85),
            ("FA-102", "Room 2", "Classroom", 170, 85),
            ("FA-103", "Room 3", "Classroom", 255, 85),
        ],
    },
    {
        "code": "FB",
        "name": "Forestry Building B",
        "color": "#79bd55",
        "bounds": (22, 190, 263, 279),
        "rooms": [
            ("FB-101", "Room 4", "Classroom", 60, 230),
            ("FB-102", "Room 5", "Classroom", 140, 230),
            ("FB-103", "Room 6", "Classroom", 224, 230),
        ],
    },
    {
        "code": "NEW",
        "name": "New Building",
        "color": "#e98237",
        "bounds": (287, 194, 400, 423),
        "rooms": [
            ("NEW-101", "Room 1", "Classroom", 343, 250),
            ("NEW-102", "Room 2", "Classroom", 343, 305),
            ("NEW-103", "Room 3", "Classroom", 343, 360),
        ],
    },
    {
        "code": "ESB",
        "name": "Engineering State Building",
        "color": "#2488c7",
        "bounds": (810, 6, 1105, 159),
        "rooms": [
            ("ESB-DE", "Room 301 (3rd Floor)", "Classroom", 850, 48),
            ("ESB-ST", "Room 302 (3rd Floor)", "Classroom", 930, 48),
            ("ESB-CL", "Room 303 (3rd Floor)", "Classroom", 1010, 48),
            ("ESB-EL", "ComLab (3rd Floor)", "Classroom", 1075, 48),
            ("ESB-LIB", "Library (2nd Floor)", "Facility", 885, 115),
            ("ESB-ELIB", "E-Library (2nd Floor)", "Facility", 1015, 115),
        ],
    },
    {
        "code": "GYM",
        "name": "NEMSU Main Gym",
        "color": "#e92332",
        "bounds": (56, 590, 338, 880),
        "rooms": [
            ("GYM-MAIN", "NEMSU Main Gym", "Facility", 196, 735),
        ],
    },
    {
        "code": "PINK",
        "name": "GEC Building (Pink)",
        "color": "#db66b1",
        "bounds": (874, 177, 1072, 267),
        "rooms": [
            ("PINK-101", "GEC Room 1", "Classroom", 922, 220),
            ("PINK-102", "GEC Room 2", "Classroom", 1025, 220),
        ],
    },
    {
        "code": "ED",
        "name": "Education Building",
        "color": "#9b59cc",
        "bounds": (1147, 270, 1398, 415),
        "rooms": [
            ("ED-101", "Education Room 1", "Classroom", 1190, 330),
            ("ED-102", "Education Room 2", "Classroom", 1270, 345),
            ("ED-103", "Education Room 3", "Classroom", 1350, 360),
        ],
    },
    {
        "code": "BTVTED",
        "name": "BTVTED Building",
        "color": "#d9d9d9",
        "bounds": (1046, 376, 1279, 521),
        "rooms": [
            ("BTV-101", "Room 1", "Classroom", 1120, 445),
            ("BTV-102", "Room 2", "Classroom", 1212, 470),
            ("BTV-103", "Room 3", "Classroom", 1260, 495),
        ],
    },
    {
        "code": "ENG",
        "name": "Engineering Rooms",
        "color": "#ffd34e",
        "bounds": (374, 730, 584, 840),
        "rooms": [
            ("ENG-R1", "Engineering Room 1", "Classroom", 410, 781),
            ("ENG-R2", "Engineering Room 2", "Classroom", 480, 781),
            ("ENG-R3", "Engineering Room 3", "Classroom", 550, 781),
        ],
    },
    {
        "code": "LAB",
        "name": "Engineering Laboratories",
        "color": "#ffd34e",
        "bounds": (584, 730, 794, 840),
        "rooms": [
            ("LAB-1", "Engineering Laboratory 1", "Laboratory", 620, 781),
            ("LAB-2", "Engineering Laboratory 2", "Laboratory", 690, 781),
            ("LAB-3", "Engineering Laboratory 3", "Laboratory", 760, 781),
        ],
    },
    {
        "code": "SHED",
        "name": "Engineering Sheds",
        "color": "#ffd34e",
        "bounds": (770, 598, 977, 778),
        "rooms": [
            ("SHED-1", "Student Shed 1", "Support", 804, 684),
            ("SHED-2", "Student Shed 2", "Support", 889, 690),
            ("SHED-3", "Student Shed 3", "Support", 864, 746),
            ("SHED-4", "Student Shed 4", "Support", 951, 627),
        ],
    },
]

ADMIN_ACCOUNT = ("Admin", "NEMSU Administrator", ADMIN_ROLE, "12345")
DEFAULT_USERS = (
    ADMIN_ACCOUNT,
    ("faculty", "NEMSU Faculty", INSTRUCTOR_ROLE, "Faculty123!"),
    (
        "maintenance",
        "NEMSU Maintenance",
        MAINTENANCE_ROLE,
        "Maintenance123!",
    ),
)


@contextmanager
def _connection(db_path: str = DB_PATH):
    connection = sqlite3.connect(db_path, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_db(db_path: str = DB_PATH) -> None:
    with _connection(db_path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN (
                    'Student/Guest', 'Instructor', 'Admin/Registrar',
                    'Maintenance Personnel'
                )),
                password_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS buildings (
                code TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                color TEXT NOT NULL,
                min_x REAL NOT NULL,
                min_y REAL NOT NULL,
                max_x REAL NOT NULL,
                max_y REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS rooms (
                code TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                building_code TEXT NOT NULL REFERENCES buildings(code),
                room_type TEXT NOT NULL,
                x REAL NOT NULL CHECK (x >= 0 AND x <= 1416),
                y REAL NOT NULL CHECK (y >= 0 AND y <= 1111)
            );
            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_code TEXT NOT NULL REFERENCES rooms(code),
                course TEXT NOT NULL,
                instructor TEXT NOT NULL,
                schedule_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                created_by TEXT NOT NULL REFERENCES users(username),
                CHECK (start_time < end_time)
            );
            CREATE TABLE IF NOT EXISTS maintenance_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_code TEXT NOT NULL REFERENCES rooms(code),
                reported_by TEXT NOT NULL REFERENCES users(username),
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                priority TEXT NOT NULL CHECK (priority IN ('Low', 'Normal', 'High', 'Urgent')),
                status TEXT NOT NULL CHECK (status IN ('Open', 'In Progress', 'Resolved')),
                assigned_to TEXT,
                maintenance_notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS schedules_date_room
                ON schedules(schedule_date, room_code, start_time);
            CREATE INDEX IF NOT EXISTS maintenance_room_status
                ON maintenance_requests(room_code, status);
            """
        )
        user_schema = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'users'"
        ).fetchone()["sql"]
        if any(role not in user_schema for role in USER_ROLES):
            connection.execute("PRAGMA foreign_keys = OFF")
            connection.execute(
                """
                CREATE TABLE users_new (
                    username TEXT PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN (
                        'Student/Guest', 'Instructor', 'Admin/Registrar',
                        'Maintenance Personnel'
                    )),
                    password_hash TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                INSERT INTO users_new (username, full_name, role, password_hash)
                SELECT username, full_name,
                    CASE role
                        WHEN 'Administrator' THEN ?
                        WHEN 'Faculty' THEN ?
                        ELSE role
                    END,
                    password_hash
                FROM users
                """,
                (ADMIN_ROLE, INSTRUCTOR_ROLE),
            )
            connection.execute("DROP TABLE users")
            connection.execute("ALTER TABLE users_new RENAME TO users")
            connection.commit()
            connection.execute("PRAGMA foreign_keys = ON")

        for building in BUILDINGS:
            min_x, min_y, max_x, max_y = building["bounds"]
            connection.execute(
                """
                INSERT INTO buildings
                    (code, name, color, min_x, min_y, max_x, max_y)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(code) DO UPDATE SET
                    name = excluded.name,
                    color = excluded.color,
                    min_x = excluded.min_x,
                    min_y = excluded.min_y,
                    max_x = excluded.max_x,
                    max_y = excluded.max_y
                """,
                (building["code"], building["name"], building["color"],
                 min_x, min_y, max_x, max_y),
            )
            for room in building["rooms"]:
                connection.execute(
                    """
                    INSERT INTO rooms
                        (code, name, building_code, room_type, x, y)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(code) DO UPDATE SET
                        name = excluded.name,
                        building_code = excluded.building_code,
                        room_type = excluded.room_type,
                        x = excluded.x,
                        y = excluded.y
                    """,
                    (room[0], room[1], building["code"], room[2], room[3], room[4]),
                )
        if connection.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            connection.executemany(
                """
                INSERT INTO users (username, full_name, role, password_hash)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (username, full_name, role, hash_password(password))
                    for username, full_name, role, password in DEFAULT_USERS
                ],
            )
        if connection.execute(
            "SELECT 1 FROM users WHERE username = ?", (ADMIN_ACCOUNT[0],)
        ).fetchone() is None:
            connection.execute(
                """
                INSERT INTO users (username, full_name, role, password_hash)
                VALUES (?, ?, ?, ?)
                """,
                (
                    ADMIN_ACCOUNT[0],
                    ADMIN_ACCOUNT[1],
                    ADMIN_ACCOUNT[2],
                    hash_password(ADMIN_ACCOUNT[3]),
                ),
            )


def get_user(username: str, db_path: str = DB_PATH) -> dict | None:
    with _connection(db_path) as connection:
        row = connection.execute(
            "SELECT username, full_name, role, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()
    return dict(row) if row else None


def fetch_users(db_path: str = DB_PATH) -> list[dict]:
    with _connection(db_path) as connection:
        rows = connection.execute(
            "SELECT username, full_name, role FROM users ORDER BY full_name, username"
        ).fetchall()
    return [dict(row) for row in rows]


def create_user(
    username: str,
    full_name: str,
    password: str,
    db_path: str = DB_PATH,
) -> dict:
    username = username.strip()
    full_name = full_name.strip()
    if not username or not full_name:
        raise ValueError("Name and username are required.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")

    try:
        with _connection(db_path) as connection:
            connection.execute(
                """
                INSERT INTO users (username, full_name, role, password_hash)
                VALUES (?, ?, ?, ?)
                """,
                (username, full_name, STUDENT_ROLE, hash_password(password)),
            )
    except sqlite3.IntegrityError as exc:
        raise ValueError("That username is already taken.") from exc

    return {
        "username": username,
        "full_name": full_name,
        "role": STUDENT_ROLE,
    }


def update_user_role(
    username: str,
    role: str,
    actor_username: str,
    db_path: str = DB_PATH,
) -> None:
    if role not in USER_ROLES:
        raise ValueError("Select a valid role.")
    with _connection(db_path) as connection:
        actor = connection.execute(
            "SELECT role FROM users WHERE username = ?", (actor_username,)
        ).fetchone()
        if actor is None or actor["role"] not in ROLE_MANAGERS:
            raise PermissionError(
                "Only administrators and maintenance personnel can update roles."
            )
        result = connection.execute(
            "UPDATE users SET role = ? WHERE username = ?", (role, username)
        )
        if result.rowcount == 0:
            raise ValueError("That user does not exist.")


def fetch_buildings(db_path: str = DB_PATH) -> list[dict]:
    with _connection(db_path) as connection:
        rows = connection.execute(
            """
            SELECT b.*, COUNT(r.code) AS room_count
            FROM buildings b LEFT JOIN rooms r ON r.building_code = b.code
            GROUP BY b.code ORDER BY b.name
            """
        ).fetchall()
    return [dict(row) for row in rows]


def fetch_rooms(db_path: str = DB_PATH) -> list[dict]:
    with _connection(db_path) as connection:
        rows = connection.execute(
            """
            SELECT r.*, b.name AS building_name, b.color AS building_color,
                   b.min_x, b.min_y, b.max_x, b.max_y
            FROM rooms r JOIN buildings b ON b.code = r.building_code
            ORDER BY b.name, r.code
            """
        ).fetchall()
    return [dict(row) for row in rows]


def get_room_statuses(moment: datetime | None = None, db_path: str = DB_PATH) -> list[dict]:
    moment = moment or datetime.now()
    today = moment.date().isoformat()
    current_time = moment.strftime("%H:%M")
    rooms = fetch_rooms(db_path)
    with _connection(db_path) as connection:
        schedules = connection.execute(
            """
            SELECT id, room_code, course, instructor, start_time, end_time
            FROM schedules WHERE schedule_date = ? ORDER BY start_time
            """,
            (today,),
        ).fetchall()
        requests = connection.execute(
            """
            SELECT id, room_code, category, description, priority, status,
                   assigned_to, created_at
            FROM maintenance_requests WHERE status != 'Resolved'
            ORDER BY CASE priority WHEN 'Urgent' THEN 0 WHEN 'High' THEN 1
                WHEN 'Normal' THEN 2 ELSE 3 END, created_at
            """
        ).fetchall()
    by_room_schedules: dict[str, list[dict]] = {}
    for row in schedules:
        by_room_schedules.setdefault(row["room_code"], []).append(dict(row))
    by_room_requests: dict[str, list[dict]] = {}
    for row in requests:
        by_room_requests.setdefault(row["room_code"], []).append(dict(row))

    for room in rooms:
        room_schedules = by_room_schedules.get(room["code"], [])
        current_class = next(
            (
                item for item in room_schedules
                if item["course"] == "Fast Mode"
                and item["start_time"] <= current_time < item["end_time"]
            ),
            None,
        ) or next(
            (
                item for item in room_schedules
                if item["start_time"] <= current_time < item["end_time"]
            ),
            None,
        )
        next_class = next(
            (item for item in room_schedules if item["start_time"] > current_time),
            None,
        )
        room["current_class"] = current_class
        room["next_class"] = next_class
        room["maintenance_requests"] = by_room_requests.get(room["code"], [])
        if room["maintenance_requests"]:
            room["status"] = "Under Maintenance"
        elif current_class:
            room["status"] = "Occupied"
        elif next_class:
            room["status"] = "Reserved"
        else:
            room["status"] = "Available"
    return rooms


def fetch_schedules(
    schedule_date: str | None = None,
    room_code: str | None = None,
    db_path: str = DB_PATH,
) -> list[dict]:
    query = """
        SELECT s.*, r.name AS room_name, r.building_code, b.name AS building_name
        FROM schedules s JOIN rooms r ON r.code = s.room_code
        JOIN buildings b ON b.code = r.building_code
    """
    conditions = []
    params: list[str] = []
    if schedule_date:
        conditions.append("s.schedule_date = ?")
        params.append(schedule_date)
    if room_code:
        conditions.append("s.room_code = ?")
        params.append(room_code)
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY s.schedule_date, s.start_time, b.name, r.code"
    with _connection(db_path) as connection:
        rows = connection.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def add_schedule(
    room_code: str,
    course: str,
    instructor: str,
    schedule_date: str,
    start_time: str,
    end_time: str,
    created_by: str,
    db_path: str = DB_PATH,
    allow_room_overlap: bool = False,
    allow_instructor_overlap: bool = False,
) -> int:
    try:
        parsed_date = datetime.strptime(schedule_date, "%Y-%m-%d").date()
        start = datetime.strptime(start_time, "%H:%M").time()
        end = datetime.strptime(end_time, "%H:%M").time()
    except ValueError as exc:
        raise ValueError("Enter a valid date and 24-hour start/end times.") from exc
    if start >= end:
        raise ValueError("The end time must be later than the start time.")
    if not course.strip() or not instructor.strip():
        raise ValueError("Course and instructor are required.")

    with _connection(db_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        room = connection.execute(
            "SELECT 1 FROM rooms WHERE code = ?", (room_code,)
        ).fetchone()
        if room is None:
            raise ValueError("Select an existing room.")
        maintenance = connection.execute(
            """
            SELECT 1 FROM maintenance_requests
            WHERE room_code = ? AND status != 'Resolved' LIMIT 1
            """,
            (room_code,),
        ).fetchone()
        if maintenance:
            raise ValueError(
                f"{room_code} is under maintenance and cannot be scheduled."
            )

        conflict_conditions = []
        conflict_params = [parsed_date.isoformat()]
        if not allow_room_overlap:
            conflict_conditions.append("s.room_code = ?")
            conflict_params.append(room_code)
        if not allow_instructor_overlap:
            conflict_conditions.append("LOWER(s.instructor) = LOWER(?)")
            conflict_params.append(instructor.strip())
        if conflict_conditions:
            conflict_params.extend(
                [end.strftime("%H:%M"), start.strftime("%H:%M")]
            )
            conflict = connection.execute(
                f"""
                SELECT s.room_code, s.instructor, s.start_time, s.end_time
                FROM schedules s
                WHERE s.schedule_date = ?
                  AND ({" OR ".join(conflict_conditions)})
                  AND s.start_time < ? AND s.end_time > ?
                LIMIT 1
                """,
                conflict_params,
            ).fetchone()
            if conflict:
                if conflict["room_code"] == room_code:
                    raise ValueError(
                        f"{room_code} already has a class from "
                        f"{conflict['start_time']} to {conflict['end_time']}."
                    )
                raise ValueError(
                    f"{conflict['instructor']} already has a class in "
                    f"{conflict['room_code']} from {conflict['start_time']} "
                    f"to {conflict['end_time']}."
                )

        cursor = connection.execute(
            """
            INSERT INTO schedules
                (room_code, course, instructor, schedule_date, start_time, end_time,
                 created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                room_code, course.strip(), instructor.strip(), parsed_date.isoformat(),
                start.strftime("%H:%M"), end.strftime("%H:%M"), created_by,
            ),
        )
        return int(cursor.lastrowid)


def delete_schedule(schedule_id: int, db_path: str = DB_PATH) -> None:
    with _connection(db_path) as connection:
        cursor = connection.execute("DELETE FROM schedules WHERE id = ?", (schedule_id,))
        if cursor.rowcount == 0:
            raise ValueError("That schedule no longer exists.")


def report_maintenance(
    room_code: str,
    reported_by: str,
    category: str,
    description: str,
    priority: str = "Normal",
    db_path: str = DB_PATH,
) -> int:
    if not description.strip():
        raise ValueError("Describe the classroom problem before submitting.")
    if priority not in ("Low", "Normal", "High", "Urgent"):
        raise ValueError("Select a valid priority.")
    now = datetime.now().isoformat(timespec="seconds")
    with _connection(db_path) as connection:
        if connection.execute(
            "SELECT 1 FROM rooms WHERE code = ?", (room_code,)
        ).fetchone() is None:
            raise ValueError("Select an existing room.")
        cursor = connection.execute(
            """
            INSERT INTO maintenance_requests
                (room_code, reported_by, category, description, priority, status,
                 created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 'Open', ?, ?)
            """,
            (room_code, reported_by, category, description.strip(), priority, now, now),
        )
        return int(cursor.lastrowid)


def fetch_maintenance_requests(
    status: str | None = None, db_path: str = DB_PATH
) -> list[dict]:
    query = """
        SELECT m.*, r.name AS room_name, r.building_code, b.name AS building_name,
               u.full_name AS reporter_name
        FROM maintenance_requests m
        JOIN rooms r ON r.code = m.room_code
        JOIN buildings b ON b.code = r.building_code
        JOIN users u ON u.username = m.reported_by
    """
    params: tuple[str, ...] = ()
    if status:
        if status not in MAINTENANCE_STATUSES:
            raise ValueError("Select a valid maintenance status.")
        query += " WHERE m.status = ?"
        params = (status,)
    query += """
        ORDER BY CASE m.status WHEN 'Open' THEN 0 WHEN 'In Progress' THEN 1 ELSE 2 END,
                 CASE m.priority WHEN 'Urgent' THEN 0 WHEN 'High' THEN 1
                    WHEN 'Normal' THEN 2 ELSE 3 END, m.created_at DESC
    """
    with _connection(db_path) as connection:
        rows = connection.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def update_maintenance_request(
    request_id: int,
    status: str,
    assigned_to: str,
    maintenance_notes: str,
    db_path: str = DB_PATH,
) -> None:
    if status not in MAINTENANCE_STATUSES:
        raise ValueError("Select a valid maintenance status.")
    now = datetime.now().isoformat(timespec="seconds")
    with _connection(db_path) as connection:
        cursor = connection.execute(
            """
            UPDATE maintenance_requests
            SET status = ?, assigned_to = ?, maintenance_notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (status, assigned_to.strip() or None, maintenance_notes.strip(), now, request_id),
        )
        if cursor.rowcount == 0:
            raise ValueError("That maintenance report no longer exists.")


def add_room(
    code: str,
    name: str,
    building_code: str,
    room_type: str,
    db_path: str = DB_PATH,
) -> None:
    code = code.strip().upper()
    name = name.strip()
    if not code or not name:
        raise ValueError("Room code and name are required.")
    if room_type not in ("Classroom", "Laboratory", "Facility", "Support"):
        raise ValueError("Select a valid room type.")
    with _connection(db_path) as connection:
        building = connection.execute(
            "SELECT min_x, min_y, max_x, max_y FROM buildings WHERE code = ?",
            (building_code,),
        ).fetchone()
        if building is None:
            raise ValueError("Select an existing building.")
        existing = connection.execute(
            "SELECT COUNT(*) FROM rooms WHERE building_code = ?", (building_code,)
        ).fetchone()[0]
        columns = 3
        x_step = (building["max_x"] - building["min_x"] - 50) / (columns - 1)
        x = building["min_x"] + 25 + (existing % columns) * x_step
        y = building["min_y"] + 28 + (existing // columns) * 24
        y = min(y, building["max_y"] - 15)
        try:
            connection.execute(
                """
                INSERT INTO rooms (code, name, building_code, room_type, x, y)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (code, name, building_code, room_type, x, y),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError("Room code already exists or room details are invalid.") from exc


def delete_room(code: str, db_path: str = DB_PATH) -> None:
    with _connection(db_path) as connection:
        room = connection.execute(
            "SELECT code FROM rooms WHERE code = ?", (code,)
        ).fetchone()
        if room is None:
            raise ValueError("That room no longer exists.")
        schedule_count = connection.execute(
            "SELECT COUNT(*) FROM schedules WHERE room_code = ?", (code,)
        ).fetchone()[0]
        request_count = connection.execute(
            "SELECT COUNT(*) FROM maintenance_requests WHERE room_code = ?", (code,)
        ).fetchone()[0]
        if schedule_count or request_count:
            raise ValueError("Rooms with schedule or maintenance history cannot be removed.")
        connection.execute("DELETE FROM rooms WHERE code = ?", (code,))
