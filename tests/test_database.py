import sqlite3
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from auth import authenticate
from database import (
    add_room,
    add_schedule,
    delete_room,
    fetch_rooms,
    fetch_schedules,
    fetch_maintenance_requests,
    get_room_statuses,
    initialize_db,
    report_maintenance,
    update_maintenance_request,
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
        self.assertEqual(user["role"], "Administrator")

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
        self.assertEqual(user["role"], "Administrator")

    def test_schedule_prevents_room_and_instructor_conflicts_but_allows_adjacent(self):
        self.add_schedule("FA-101", "Instructor One", "09:00", "10:00")
        self.add_schedule("FA-101", "Instructor Two", "10:00", "11:00")
        with self.assertRaisesRegex(ValueError, "already has a class"):
            self.add_schedule("FA-101", "Instructor Three", "09:30", "10:30")
        with self.assertRaisesRegex(ValueError, "already has a class"):
            self.add_schedule("FA-102", "Instructor One", "09:30", "10:30")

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
