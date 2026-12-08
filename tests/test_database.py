import sqlite3
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from auth import authenticate
from database import (
    ADMIN_ROLE,
    INSTRUCTOR_ROLE,
    MAINTENANCE_ROLE,
    STUDENT_ROLE,
    add_room,
    add_schedule,
    create_user,
    delete_room,
    fetch_rooms,
    fetch_schedules,
    fetch_maintenance_requests,
    get_user,
    get_room_statuses,
    initialize_db,
    report_maintenance,
    update_maintenance_request,
    update_user_role,
)


class DatabaseWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "test.sqlite")
        initialize_db(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def add_schedule(self, room, instructor, start, end, schedule_date=None):
        return add_schedule(
            room,
            "COMP101",
            instructor,
            schedule_date or datetime.now().date().isoformat(),
            start,
            end,
            "Admin",
            self.db_path,
        )

    def test_requested_admin_account_is_seeded_and_added_to_existing_databases(self):
        user = authenticate("Admin", "12345", self.db_path)
        self.assertIsNotNone(user)
        self.assertEqual(user["role"], ADMIN_ROLE)

    def test_create_user_registers_student_with_a_hashed_password(self):
        user = create_user(
            "  newstudent  ", "  New Student  ", "SecurePass123", self.db_path
        )

        self.assertEqual(user, {
            "username": "newstudent",
            "full_name": "New Student",
            "role": STUDENT_ROLE,
        })
        self.assertEqual(
            authenticate("newstudent", "SecurePass123", self.db_path), user
        )
        self.assertIsNone(authenticate("newstudent", "SecurePass124", self.db_path))

    def test_create_user_rejects_duplicate_username_and_invalid_fields(self):
        with self.assertRaisesRegex(ValueError, "already taken"):
            create_user("faculty", "Another Faculty", "SecurePass123", self.db_path)
        with self.assertRaisesRegex(ValueError, "required"):
            create_user("newstudent", " ", "SecurePass123", self.db_path)
        with self.assertRaisesRegex(ValueError, "at least 8"):
            create_user("newstudent", "New Student", "short", self.db_path)

    def test_only_admin_and_maintenance_can_change_roles(self):
        create_user("student", "New Student", "SecurePass123", self.db_path)

        with self.assertRaisesRegex(PermissionError, "Only administrators"):
            update_user_role("student", INSTRUCTOR_ROLE, "student", self.db_path)
        self.assertEqual(get_user("student", self.db_path)["role"], STUDENT_ROLE)

        update_user_role("student", INSTRUCTOR_ROLE, "Admin", self.db_path)
        self.assertEqual(get_user("student", self.db_path)["role"], INSTRUCTOR_ROLE)

        update_user_role("student", ADMIN_ROLE, "maintenance", self.db_path)
        self.assertEqual(get_user("student", self.db_path)["role"], ADMIN_ROLE)

    def test_role_update_rejects_unknown_role_and_user(self):
        with self.assertRaisesRegex(ValueError, "valid role"):
            update_user_role("faculty", "Owner", "Admin", self.db_path)
        with self.assertRaisesRegex(ValueError, "does not exist"):
            update_user_role("missing", INSTRUCTOR_ROLE, "Admin", self.db_path)

    def test_initialization_migrates_existing_roles(self):
        legacy_path = str(Path(self.temp_dir.name) / "legacy.sqlite")
        with sqlite3.connect(legacy_path) as connection:
            connection.execute(
                """
                CREATE TABLE users (
                    username TEXT PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN (
                        'Administrator', 'Faculty', 'Maintenance Personnel'
                    )),
                    password_hash TEXT NOT NULL
                )
                """
            )
            connection.executemany(
                "INSERT INTO users VALUES (?, ?, ?, ?)",
                [
                    ("legacy_admin", "Legacy Admin", "Administrator", "hash-a"),
                    ("legacy_faculty", "Legacy Instructor", "Faculty", "hash-f"),
                    ("legacy_maintenance", "Legacy Maintenance",
                     "Maintenance Personnel", "hash-m"),
                ],
            )
            connection.execute(
                """
                CREATE TABLE schedules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room_code TEXT NOT NULL,
                    course TEXT NOT NULL,
                    instructor TEXT NOT NULL,
                    schedule_date TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    created_by TEXT NOT NULL REFERENCES users(username),
                    CHECK (start_time < end_time)
                )
                """
            )
            connection.execute(
                """
                INSERT INTO schedules
                    (room_code, course, instructor, schedule_date, start_time,
                     end_time, created_by)
                VALUES ('FA-101', 'COMP101', 'Legacy Instructor', '2026-01-01',
                        '09:00', '10:00', 'legacy_faculty')
                """
            )

        initialize_db(legacy_path)

        self.assertEqual(get_user("legacy_admin", legacy_path)["role"], ADMIN_ROLE)
        self.assertEqual(
            get_user("legacy_faculty", legacy_path)["role"], INSTRUCTOR_ROLE
        )
        self.assertEqual(
            get_user("legacy_maintenance", legacy_path)["role"], MAINTENANCE_ROLE
        )
        self.assertEqual(
            get_user("legacy_admin", legacy_path)["password_hash"], "hash-a"
        )
        with sqlite3.connect(legacy_path) as connection:
            self.assertEqual(
                connection.execute(
                    "SELECT created_by FROM schedules WHERE id = 1"
                ).fetchone()[0],
                "legacy_faculty",
            )
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_campus_catalog_has_all_requested_room_groups(self):
        rooms = fetch_rooms(self.db_path)
        self.assertEqual(len(rooms), 34)
        counts = {}
        for room in rooms:
            counts[room["building_code"]] = counts.get(room["building_code"], 0) + 1
        self.assertEqual(
            counts,
            {
                "FA": 3,
                "FB": 3,
                "NEW": 3,
                "ESB": 6,
                "GYM": 1,
                "PINK": 2,
                "ED": 3,
                "BTVTED": 3,
                "ENG": 3,
                "LAB": 3,
                "SHED": 4,
            },
        )
        by_code = {room["code"]: room for room in rooms}
        self.assertEqual(by_code["ESB-DE"]["name"], "Room 301 (3rd Floor)")
        self.assertEqual(by_code["ESB-ELIB"]["name"], "E-Library (2nd Floor)")
        self.assertEqual(by_code["GYM-MAIN"]["name"], "NEMSU Main Gym")
        self.assertEqual(by_code["FB-103"]["name"], "Room 6")

    def test_initialization_updates_catalog_without_removing_schedule_history(self):
        self.add_schedule("ESB-DE", "Instructor One", "09:00", "10:00")
        with sqlite3.connect(self.db_path) as connection:
            connection.execute(
                "UPDATE rooms SET name = 'Old placeholder' WHERE code = 'ESB-DE'"
            )

        initialize_db(self.db_path)

        room = next(item for item in fetch_rooms(self.db_path) if item["code"] == "ESB-DE")
        self.assertEqual(room["name"], "Room 301 (3rd Floor)")
        self.assertEqual(len(fetch_schedules(room_code="ESB-DE", db_path=self.db_path)), 1)

        with sqlite3.connect(self.db_path) as connection:
            connection.execute("DELETE FROM users WHERE username = 'Admin'")
        initialize_db(self.db_path)

        user = authenticate("Admin", "12345", self.db_path)
        self.assertIsNotNone(user)
        self.assertEqual(user["role"], ADMIN_ROLE)

    def test_schedule_prevents_room_and_instructor_conflicts_but_allows_adjacent(self):
        self.add_schedule("FA-101", "Instructor One", "09:00", "10:00")
        self.add_schedule("FA-101", "Instructor Two", "10:00", "11:00")
        with self.assertRaisesRegex(ValueError, "already has a class"):
            self.add_schedule("FA-101", "Instructor Three", "09:30", "10:30")
        with self.assertRaisesRegex(ValueError, "already has a class"):
            self.add_schedule("FA-102", "Instructor One", "09:30", "10:30")

    def test_admin_fast_mode_can_run_simultaneous_sessions_in_multiple_rooms(self):
        add_schedule(
            "FA-101",
            "COMP101",
            "Instructor One",
            "2026-01-01",
            "09:00",
            "10:00",
            "Admin",
            self.db_path,
            allow_room_overlap=True,
            allow_instructor_overlap=True,
        )
        add_schedule(
            "FA-102",
            "Fast Mode",
            "Admin",
            "2026-01-01",
            "09:00",
            "10:00",
            "Admin",
            self.db_path,
            allow_room_overlap=True,
            allow_instructor_overlap=True,
        )

        schedules = fetch_schedules("2026-01-01", db_path=self.db_path)
        self.assertEqual(
            {schedule["room_code"] for schedule in schedules},
            {"FA-101", "FA-102"},
        )

    def test_maintenance_overrides_schedule_and_resolution_restores_occupancy(self):
        today = datetime.now().date().isoformat()
        self.add_schedule("FA-101", "Instructor One", "09:00", "10:00", today)
        request_id = report_maintenance(
            "FA-101",
            "faculty",
            "Electrical",
            "Projector outlet is loose",
            db_path=self.db_path,
        )
        moment = datetime.combine(datetime.now().date(), datetime.strptime("09:30", "%H:%M").time())
        room = next(
            item for item in get_room_statuses(moment=moment, db_path=self.db_path)
            if item["code"] == "FA-101"
        )
        self.assertEqual(room["status"], "Under Maintenance")

        update_maintenance_request(
            request_id, "Resolved", "Technician", "Outlet secured", self.db_path
        )
        room = next(
            item for item in get_room_statuses(moment=moment, db_path=self.db_path)
            if item["code"] == "FA-101"
        )
        self.assertEqual(room["status"], "Occupied")

    def test_room_status_changes_from_reserved_to_occupied_to_available(self):
        moment = datetime(2026, 1, 1, 9, 30)
        self.add_schedule(
            "FA-101", "Instructor One", "10:00", "11:00", moment.date().isoformat()
        )

        def room_status(at):
            return next(
                item["status"]
                for item in get_room_statuses(moment=at, db_path=self.db_path)
                if item["code"] == "FA-101"
            )

        self.assertEqual(room_status(moment), "Reserved")
        self.assertEqual(room_status(datetime(2026, 1, 1, 10, 30)), "Occupied")
        self.assertEqual(room_status(datetime(2026, 1, 1, 11, 0)), "Available")

    def test_fast_mode_schedule_marks_room_occupied_during_selected_duration(self):
        add_schedule(
            "FA-101",
            "Fast Mode",
            "NEMSU Faculty",
            "2026-01-01",
            "09:00",
            "09:30",
            "faculty",
            self.db_path,
        )

        room = next(
            item
            for item in get_room_statuses(
                datetime(2026, 1, 1, 9, 15), self.db_path
            )
            if item["code"] == "FA-101"
        )

        self.assertEqual(room["status"], "Occupied")
        self.assertEqual(room["current_class"]["course"], "Fast Mode")

    def test_sheds_can_be_scheduled_and_become_occupied(self):
        add_schedule(
            "SHED-1",
            "Study Session",
            "NEMSU Faculty",
            "2026-01-01",
            "09:00",
            "10:00",
            "faculty",
            self.db_path,
        )

        shed = next(
            item
            for item in get_room_statuses(
                datetime(2026, 1, 1, 9, 15), self.db_path
            )
            if item["code"] == "SHED-1"
        )
        self.assertEqual(shed["status"], "Occupied")
        self.assertEqual(shed["current_class"]["course"], "Study Session")

    def test_fast_mode_can_overlap_room_schedule_and_remains_visible_as_active(self):
        self.add_schedule(
            "FA-101", "Instructor One", "09:00", "10:00", "2026-01-01"
        )
        add_schedule(
            "FA-101",
            "Fast Mode",
            "Fast Mode User",
            "2026-01-01",
            "09:15",
            "09:45",
            "faculty",
            self.db_path,
            allow_room_overlap=True,
        )

        room = next(
            item
            for item in get_room_statuses(
                datetime(2026, 1, 1, 9, 20), self.db_path
            )
            if item["code"] == "FA-101"
        )
        self.assertEqual(room["current_class"]["course"], "Fast Mode")

        with self.assertRaisesRegex(ValueError, "already has a class"):
            add_schedule(
                "FA-102",
                "Fast Mode",
                "Instructor One",
                "2026-01-01",
                "09:15",
                "09:45",
                "faculty",
                self.db_path,
                allow_room_overlap=True,
            )

    def test_rooms_with_history_cannot_be_removed(self):
        add_room("FA-104", "Room 4", "FA", "Classroom", self.db_path)
        report_maintenance(
            "FA-104", "faculty", "Furniture", "Broken desk", db_path=self.db_path
        )
        with self.assertRaisesRegex(ValueError, "history"):
            delete_room("FA-104", self.db_path)
        self.assertEqual(len(fetch_maintenance_requests(db_path=self.db_path)), 1)


if __name__ == "__main__":
    unittest.main()
