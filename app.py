from datetime import date, datetime, time, timedelta
from html import escape

import pandas as pd
import plotly.express as px
import streamlit as st

from auth import authenticate, create_account
from campus_map import STATUS_COLORS, campus_map_figure
from database import (
    MAINTENANCE_STATUSES,
    add_room,
    add_schedule,
    delete_room,
    delete_schedule,
    fetch_buildings,
    fetch_maintenance_requests,
    fetch_rooms,
    fetch_schedules,
    fetch_users,
    get_user,
    get_room_statuses,
    initialize_db,
    ADMIN_ROLE,
    INSTRUCTOR_ROLE,
    MAINTENANCE_ROLE,
    ROLE_MANAGERS,
    STUDENT_ROLE,
    USER_ROLES,
    report_maintenance,
    update_maintenance_request,
    update_user_role,
)


st.set_page_config(
    page_title="NEMSU Classroom Monitoring System",
    page_icon="🏫",
    layout="wide",
    initial_sidebar_state="expanded",
)

FAST_MODE_ROLES = (INSTRUCTOR_ROLE, ADMIN_ROLE, MAINTENANCE_ROLE)


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        :root { --navy:#10263b; --blue:#14558a; --muted:#607487; --line:#e4ebf1; }
        html { font-size:150%; }
        html, body, [class*="css"] { font-family:Inter,ui-sans-serif,system-ui,sans-serif; }
        .stApp { background:linear-gradient(180deg,#f6f9fc 0%,#f2f6fa 100%); color:var(--navy); }
        h1,h2,h3 { font-family:Inter,ui-sans-serif,system-ui,sans-serif; color:var(--navy); }
        [data-testid="stSidebar"] { background:#10263b; }
        [data-testid="stSidebar"] * { color:#f4f8fc; }
        [data-testid="stSidebar"] [data-testid="stRadio"] label { padding:5px 0; }
        [data-testid="stMetric"] { background:#fff; border:1px solid var(--line); padding:15px 18px; border-radius:14px; box-shadow:0 3px 14px #18334c0a; transition:transform .18s ease,box-shadow .18s ease; }
        [data-testid="stMetric"]:hover { transform:translateY(-3px); box-shadow:0 8px 20px #18334c1a; }
        [data-testid="stMetricLabel"] { color:#607487; }
        .page-kicker { color:#2167a1; font-size:.78rem; font-weight:700; letter-spacing:.12em; text-transform:uppercase; }
        .status-pill { display:inline-block; padding:5px 11px; border-radius:999px; font-size:.82rem; font-weight:700; color:white; }
        .legend { display:flex; flex-wrap:wrap; gap:16px; padding:10px 0 2px; color:#516679; font-size:.86rem; }
        .legend span { display:inline-flex; align-items:center; gap:7px; }
        .legend i { width:11px; height:11px; border-radius:50%; display:inline-block; }
        div[data-testid="stForm"] { background:#fff; border:1px solid var(--line); border-radius:14px; padding:16px; }
        [data-testid="stVerticalBlockBorderWrapper"] { border-color:var(--line)!important; border-radius:14px; background:#fff; }
        .stApp button, .stApp [role="button"] { transition:transform .16s ease,box-shadow .16s ease,background-color .16s ease; }
        .stApp button:hover, .stApp [role="button"]:hover { transform:translateY(-1px); box-shadow:0 5px 12px #18334c20; }
        .stApp button:focus-visible, .stApp [role="button"]:focus-visible, .stApp input:focus-visible, .stApp textarea:focus-visible, .stApp [role="combobox"]:focus-visible { outline:3px solid #4b9de0; outline-offset:2px; }
        [data-testid="stRadio"] label { border-radius:8px; transition:background-color .16s ease; }
        [data-testid="stRadio"] label:hover { background-color:#14558a1a; }
        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after { transition-duration:.01ms!important; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, subtitle: str) -> None:
    st.markdown('<div class="page-kicker">NEMSU · SMART CAMPUS</div>', unsafe_allow_html=True)
    st.title(title)
    st.caption(subtitle)


def status_pill(status: str) -> None:
    color = STATUS_COLORS.get(status, "#64748b")
    text_color = "#24364a" if status == "Reserved" else "#ffffff"
    st.markdown(
        f'<span class="status-pill" style="background:{color};color:{text_color}">'
        f"{escape(status)}</span>",
        unsafe_allow_html=True,
    )


def login_page() -> None:
    _, center, _ = st.columns([1, 1.2, 1])
    with center:
        with st.container(border=True):
            st.markdown(
                '<div class="page-kicker">NORTH EASTERN MINDANAO STATE UNIVERSITY</div>',
                unsafe_allow_html=True,
            )
            st.title("Classroom Monitoring System")
            account_action = st.radio(
                "Account",
                ("Sign in", "Create account"),
                horizontal=True,
                label_visibility="collapsed",
            )
            if account_action == "Sign in":
                st.write(
                    "Sign in to view campus room availability, schedules, and maintenance."
                )
                with st.form("login_form"):
                    username = st.text_input("Username", autocomplete="username")
                    password = st.text_input(
                        "Password", type="password", autocomplete="current-password"
                    )
                    submitted = st.form_submit_button(
                        "Sign in", type="primary", width="stretch"
                    )
                if submitted:
                    user = authenticate(username, password)
                    if user is None:
                        st.error("Incorrect username or password.")
                    else:
                        st.session_state["user"] = user
                        st.rerun()
            else:
                st.write("Create a Student/Guest account to view the campus monitor.")
                with st.form("create_account_form"):
                    full_name = st.text_input("Full name", autocomplete="name")
                    username = st.text_input("Username", autocomplete="username")
                    password = st.text_input(
                        "Password",
                        type="password",
                        autocomplete="new-password",
                        help="Use at least 8 characters.",
                    )
                    confirm_password = st.text_input(
                        "Confirm password",
                        type="password",
                        autocomplete="new-password",
                    )
                    submitted = st.form_submit_button(
                        "Create account", type="primary", width="stretch"
                    )
                if submitted:
                    if password != confirm_password:
                        st.error("Passwords do not match.")
                    else:
                        try:
                            user = create_account(username, full_name, password)
                        except ValueError as exc:
                            st.error(str(exc))
                        else:
                            st.session_state["user"] = user
                            st.rerun()


def status_legend() -> None:
    items = "".join(
        f'<span><i style="background:{STATUS_COLORS[key]}"></i>{label}</span>'
        for key, label in (
            ("Available", "Available"),
            ("Occupied", "Occupied"),
            ("Reserved", "Reserved"),
            ("Under Maintenance", "Under Maintenance"),
        )
    )
    st.markdown(f'<div class="legend">{items}</div>', unsafe_allow_html=True)


def show_room_details(room: dict) -> None:
    st.subheader(f"{room['code']} · {room['name']}")
    st.caption(f"{room['building_name']} · {room['room_type']}")
    status_pill(room["status"])
    current_class = room["current_class"]
    next_class = room["next_class"]
    if room["status"] == "Occupied" and current_class:
        st.markdown(f"**Class in progress:** {current_class['course']}")
        st.write(
            f"{current_class['start_time']}–{current_class['end_time']} · "
            f"{current_class['instructor']}"
        )
    elif room["status"] == "Reserved" and next_class:
        st.markdown(f"**Next class:** {next_class['course']}")
        st.write(f"{next_class['start_time']} · {next_class['instructor']}")
    elif room["status"] == "Under Maintenance":
        st.markdown("**Room unavailable until the open maintenance work is resolved.**")
    else:
        st.markdown("**No active or upcoming class today.**")

    with st.expander("Today's room schedule", expanded=True):
        schedule = fetch_schedules(date.today().isoformat(), room["code"])
        if schedule:
            st.dataframe(
                pd.DataFrame(schedule)[
                    ["start_time", "end_time", "course", "instructor"]
                ].rename(
                    columns={
                        "start_time": "Start",
                        "end_time": "End",
                        "course": "Course",
                        "instructor": "Instructor",
                    }
                ),
                hide_index=True,
                width="stretch",
            )
        else:
            st.caption("No classes scheduled for today.")

    issues = room["maintenance_requests"]
    with st.expander(f"Open maintenance reports ({len(issues)})"):
        if issues:
            for issue in issues:
                st.markdown(
                    f"**#{issue['id']} · {escape(issue['category'])} · "
                    f"{escape(issue['priority'])}** — {escape(issue['status'])}"
                )
                st.write(issue["description"])
                if issue["assigned_to"]:
                    st.caption(f"Assigned to {issue['assigned_to']}")
        else:
            st.caption("No open maintenance reports.")


def dashboard(user: dict) -> None:
    page_header("Campus overview", f"Welcome, {user['full_name']}. Live campus snapshot.")
    rooms = get_room_statuses()
    room_frame = pd.DataFrame(rooms)
    status_counts = room_frame["status"].value_counts()
    metrics = st.columns(4)
    for column, status in zip(
        metrics, ("Available", "Occupied", "Reserved", "Under Maintenance")
    ):
        column.metric(status, int(status_counts.get(status, 0)))

    today_schedules = fetch_schedules(date.today().isoformat())
    open_requests = fetch_maintenance_requests()
    first, second = st.columns([1.55, 1])
    with first:
        st.subheader("Today's classes")
        if today_schedules:
            schedule_frame = pd.DataFrame(today_schedules)
            schedule_frame["Room"] = (
                schedule_frame["room_code"] + " · " + schedule_frame["room_name"]
            )
            st.dataframe(
                schedule_frame[
                    ["start_time", "end_time", "Room", "course", "instructor", "building_name"]
                ].rename(
                    columns={
                        "start_time": "Start",
                        "end_time": "End",
                        "course": "Course",
                        "instructor": "Instructor",
                        "building_name": "Building",
                    }
                ),
                hide_index=True,
                width="stretch",
            )
        else:
            st.info("No classes are scheduled for today.")
    with second:
        st.subheader("Maintenance queue")
        if open_requests:
            for request in open_requests[:5]:
                st.markdown(
                    f"**{request['room_code']} · {escape(request['category'])}**"
                )
                st.caption(
                    f"{request['priority']} priority · {request['status']} · "
                    f"{request['building_name']}"
                )
        else:
            st.success("No open maintenance reports.")

    st.subheader("Room status by building")
    by_building = (
        room_frame.groupby(["building_name", "status"])
        .size()
        .rename("rooms")
        .reset_index()
    )
    chart = px.bar(
        by_building,
        x="building_name",
        y="rooms",
        color="status",
        color_discrete_map=STATUS_COLORS,
        barmode="stack",
        labels={"building_name": "Building", "rooms": "Rooms"},
    )
    chart.update_layout(
        legend_title_text="",
        margin={"t": 15, "b": 10},
        font={"size": 18},
        hoverlabel={"font": {"size": 18}},
    )
    st.plotly_chart(chart, width="stretch")


def classroom_monitoring() -> None:
    page_header(
        "Classroom monitoring",
        "Select a room on the campus plan to see live availability, classes, and maintenance.",
    )
    rooms = get_room_statuses()
    status_legend()
    map_filter = st.selectbox(
        "Map filter",
        options=("New model", "Specialized"),
        index=0,
        key="campus_map_filter",
    )
    try:
        selection = st.plotly_chart(
            campus_map_figure(rooms, map_filter),
            width="stretch",
            key="campus_map",
            on_select="rerun",
            selection_mode="points",
            config={"scrollZoom": False, "displayModeBar": False},
        )
    except FileNotFoundError as exc:
        st.error(str(exc))
        return

    selected_code = None
    selection_data = selection.get("selection", {}) if selection else {}
    points = selection_data.get("points", [])
    if points:
        selected = points[-1].get("customdata")
        if isinstance(selected, (list, tuple)):
            selected = selected[0] if selected else None
        if selected in {room["code"] for room in rooms}:
            selected_code = selected

    room_by_code = {room["code"]: room for room in rooms}
    room_codes = [room["code"] for room in rooms]
    dropdown_code = st.selectbox(
        "Selected classroom",
        options=room_codes,
        format_func=lambda code: (
            f"{code} · {room_by_code[code]['building_name']} · "
            f"{room_by_code[code]['status']}"
        ),
        index=room_codes.index(selected_code) if selected_code else 0,
    )
    show_room_details(room_by_code[selected_code or dropdown_code])


def fast_mode_page(user: dict) -> None:
    page_header(
        "Fast Mode",
        "Choose a room and reserve it for immediate use without filling out a class schedule.",
    )
    if user["role"] not in FAST_MODE_ROLES:
        st.error(
            "Fast Mode is available to instructors, Admin/Registrar users, and "
            "Maintenance Personnel."
        )
        return

    rooms = [
        room
        for room in get_room_statuses()
        if room["room_type"] != "Support"
    ]
    room_by_code = {room["code"]: room for room in rooms}
    map_filter = st.selectbox(
        "Map filter",
        options=("New model", "Specialized"),
        key="fast_mode_map_filter",
    )
    try:
        selection = st.plotly_chart(
            campus_map_figure(rooms, map_filter),
            width="stretch",
            key="fast_mode_map",
            on_select="rerun",
            selection_mode="points",
            config={"scrollZoom": False, "displayModeBar": False},
        )
    except FileNotFoundError as exc:
        st.error(str(exc))
        return

    selected_code = None
    selection_data = selection.get("selection", {}) if selection else {}
    points = selection_data.get("points", [])
    if points:
        selected = points[-1].get("customdata")
        if isinstance(selected, (list, tuple)):
            selected = selected[0] if selected else None
        if selected in room_by_code:
            selected_code = selected

    if selected_code is None:
        st.info("Click a room marker on the map to select it.")
        return

    room = room_by_code[selected_code]
    status_pill(room["status"])

    duration_options = ("30 minutes", "1 hour", "2 hours", "3 hours", "Custom time")
    duration_choice = st.radio(
        "How long will you use this room?",
        duration_options,
        horizontal=True,
        key="fast_mode_duration",
    )
    if duration_choice == "Custom time":
        duration_minutes = int(
            st.number_input(
                "Custom duration (minutes)",
                min_value=1,
                max_value=1440,
                value=60,
                step=1,
            )
        )
    else:
        duration_minutes = {
            "30 minutes": 30,
            "1 hour": 60,
            "2 hours": 120,
            "3 hours": 180,
        }[duration_choice]

    if room["status"] == "Under Maintenance":
        st.info("Rooms under maintenance cannot be used in Fast Mode.")
        return
    if room["status"] in ("Occupied", "Reserved"):
        st.warning(
            "Starting Fast Mode will create an overlapping reservation for this room."
        )

    if st.button("Start room use", type="primary"):
        starts_at = datetime.now().replace(second=0, microsecond=0)
        ends_at = starts_at + timedelta(minutes=duration_minutes)
        if ends_at.date() != starts_at.date():
            st.error("Fast Mode sessions must end before midnight.")
            return
        try:
            add_schedule(
                selected_code,
                "Fast Mode",
                user["full_name"],
                starts_at.date().isoformat(),
                starts_at.strftime("%H:%M"),
                ends_at.strftime("%H:%M"),
                user["username"],
                allow_room_overlap=True,
            )
            st.success(
                f"{selected_code} is reserved until {ends_at.strftime('%I:%M %p')}."
            )
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))


def scheduling_page(user: dict) -> None:
    page_header(
        "Class scheduling", "View room bookings and avoid room or instructor conflicts."
    )
    is_admin = user["role"] == ADMIN_ROLE
    can_add_schedule = user["role"] in (
        INSTRUCTOR_ROLE,
        ADMIN_ROLE,
        MAINTENANCE_ROLE,
    )
    selected_date = st.date_input("Schedule date", value=date.today(), key="schedule_date")
    if can_add_schedule:
        st.subheader("Add a class")
        rooms = [room for room in fetch_rooms() if room["room_type"] != "Support"]
        with st.form("schedule_form"):
            room_code = st.selectbox(
                "Classroom",
                [room["code"] for room in rooms],
                format_func=lambda code: next(
                    f"{room['code']} · {room['building_name']}"
                    for room in rooms
                    if room["code"] == code
                ),
            )
            course = st.text_input("Course or class")
            instructor = st.text_input("Instructor")
            col_a, col_b = st.columns(2)
            start_time = col_a.time_input(
                "Start time", value=time(9, 0), step=timedelta(minutes=30)
            )
            end_time = col_b.time_input(
                "End time", value=time(10, 0), step=timedelta(minutes=30)
            )
            submitted = st.form_submit_button("Save schedule", type="primary")
        if submitted:
            try:
                add_schedule(
                    room_code,
                    course,
                    instructor,
                    selected_date.isoformat(),
                    start_time.strftime("%H:%M"),
                    end_time.strftime("%H:%M"),
                    user["username"],
                )
                st.success("Class schedule saved.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    else:
        st.info(
            "Instructors, Admin/Registrar users, and Maintenance Personnel can add "
            "class schedules."
        )

    schedules = fetch_schedules(selected_date.isoformat())
    st.subheader(f"Classes on {selected_date.strftime('%A, %B %d, %Y')}")
    if not schedules:
        st.info("No classes are scheduled for this date.")
        return
    frame = pd.DataFrame(schedules)
    frame["Room"] = frame["room_code"] + " · " + frame["room_name"]
    st.dataframe(
        frame[["start_time", "end_time", "Room", "course", "instructor", "building_name"]]
        .rename(
            columns={
                "start_time": "Start",
                "end_time": "End",
                "course": "Course",
                "instructor": "Instructor",
                "building_name": "Building",
            }
        ),
        hide_index=True,
        width="stretch",
    )
    if is_admin:
        with st.expander("Remove a schedule"):
            labels = {
                row["id"]: (
                    f"{row['start_time']} · {row['room_code']} · "
                    f"{row['course']} ({row['instructor']})"
                )
                for row in schedules
            }
            schedule_id = st.selectbox(
                "Schedule", list(labels), format_func=lambda item: labels[item]
            )
            if st.button("Remove selected schedule", type="secondary"):
                try:
                    delete_schedule(schedule_id)
                    st.success("Schedule removed.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))


def maintenance_page(user: dict) -> None:
    page_header(
        "Maintenance", "Report classroom issues and track repair work through resolution."
    )
    can_report = user["role"] in (INSTRUCTOR_ROLE, ADMIN_ROLE)
    can_update = user["role"] in (MAINTENANCE_ROLE, ADMIN_ROLE)
    if can_report:
        with st.expander("Report a classroom problem", expanded=True):
            rooms = fetch_rooms()
            with st.form("maintenance_report_form"):
                room_code = st.selectbox(
                    "Room",
                    [room["code"] for room in rooms],
                    format_func=lambda code: next(
                        f"{room['code']} · {room['building_name']}"
                        for room in rooms
                        if room["code"] == code
                    ),
                )
                category = st.selectbox(
                    "Problem category",
                    ["Electrical", "Furniture", "Cleaning", "HVAC", "Network/AV", "Other"],
                )
                priority = st.select_slider(
                    "Priority", options=["Low", "Normal", "High", "Urgent"], value="Normal"
                )
                description = st.text_area("Problem description", max_chars=1200)
                submitted = st.form_submit_button("Submit report", type="primary")
            if submitted:
                try:
                    report_maintenance(
                        room_code, user["username"], category, description, priority
                    )
                    st.success("Maintenance report submitted.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
    elif not can_update:
        st.info("Instructors can submit classroom problems from this page.")

    requests = fetch_maintenance_requests()
    if not requests:
        st.success("There are no active maintenance reports.")
        return

    st.subheader("Active maintenance reports")
    for request in requests:
        with st.container(border=True):
            col_info, col_action = st.columns([1.15, 1])
            with col_info:
                st.markdown(
                    f"**#{request['id']} · {request['room_code']} · "
                    f"{escape(request['category'])}**"
                )
                st.caption(
                    f"{request['building_name']} · {request['priority']} priority · "
                    f"Reported by {request['reporter_name']} · "
                    f"{request['created_at'][:16].replace('T', ' ')}"
                )
                st.write(request["description"])
                if request["maintenance_notes"]:
                    st.caption(f"Progress note: {request['maintenance_notes']}")
            with col_action:
                if can_update:
                    with st.form(f"maintenance_update_{request['id']}"):
                        current_index = MAINTENANCE_STATUSES.index(request["status"])
                        status = st.selectbox(
                            "Repair status",
                            MAINTENANCE_STATUSES,
                            index=current_index,
                            key=f"status_{request['id']}",
                        )
                        assigned_to = st.text_input(
                            "Assigned to",
                            value=request["assigned_to"] or user["full_name"],
                            key=f"assigned_{request['id']}",
                        )
                        notes = st.text_area(
                            "Progress notes",
                            value=request["maintenance_notes"],
                            key=f"notes_{request['id']}",
                        )
                        submitted = st.form_submit_button("Update repair")
                    if submitted:
                        try:
                            update_maintenance_request(
                                request["id"], status, assigned_to, notes
                            )
                            st.success("Maintenance progress updated.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
                else:
                    st.markdown(f"**Status:** {request['status']}")
                    if request["assigned_to"]:
                        st.caption(f"Assigned to {request['assigned_to']}")
    if can_update:
        with st.expander("Resolved maintenance history"):
            resolved = fetch_maintenance_requests("Resolved")
            if resolved:
                st.dataframe(
                    pd.DataFrame(resolved)[
                        ["id", "room_code", "category", "priority", "assigned_to", "updated_at"]
                    ].rename(
                        columns={
                            "id": "ID",
                            "room_code": "Room",
                            "category": "Category",
                            "priority": "Priority",
                            "assigned_to": "Assigned to",
                            "updated_at": "Last updated",
                        }
                    ),
                    hide_index=True,
                    width="stretch",
                )
            else:
                st.caption("No resolved reports yet.")


def analytics_page() -> None:
    page_header("Campus analytics", "Room utilization and maintenance activity.")
    rooms = get_room_statuses()
    room_frame = pd.DataFrame(rooms)
    schedules = fetch_schedules()
    requests = []
    for status in MAINTENANCE_STATUSES:
        requests.extend(fetch_maintenance_requests(status))

    left, right = st.columns(2)
    with left:
        st.subheader("Current room status")
        counts = (
            room_frame.groupby("status").size().rename("Rooms").reset_index()
            .sort_values("Rooms", ascending=False)
        )
        chart = px.pie(
            counts,
            names="status",
            values="Rooms",
            hole=0.56,
            color="status",
            color_discrete_map=STATUS_COLORS,
        )
        chart.update_layout(
            legend_title_text="",
            margin={"t": 10, "b": 10},
            font={"size": 18},
            hoverlabel={"font": {"size": 18}},
        )
        st.plotly_chart(chart, width="stretch")
    with right:
        st.subheader("Scheduled teaching hours")
        if schedules:
            schedule_frame = pd.DataFrame(schedules)
            schedule_frame["hours"] = schedule_frame.apply(
                lambda row: (
                    datetime.strptime(row["end_time"], "%H:%M")
                    - datetime.strptime(row["start_time"], "%H:%M")
                ).total_seconds() / 3600,
                axis=1,
            )
            by_building = (
                schedule_frame.groupby("building_name")["hours"].sum()
                .reset_index().sort_values("hours", ascending=False)
            )
            chart = px.bar(
                by_building,
                x="building_name",
                y="hours",
                labels={"building_name": "Building", "hours": "Class hours"},
                color="hours",
                color_continuous_scale=["#bdd8ed", "#14558a"],
            )
            chart.update_layout(
                coloraxis_showscale=False,
                margin={"t": 10, "b": 10},
                font={"size": 18},
                hoverlabel={"font": {"size": 18}},
            )
            st.plotly_chart(chart, width="stretch")
        else:
            st.info("Schedule classes to see teaching-hour trends.")

    st.subheader("Maintenance reports")
    if requests:
        maintenance_frame = pd.DataFrame(requests)
        maintenance_frame["month"] = pd.to_datetime(
            maintenance_frame["created_at"]
        ).dt.to_period("M").astype(str)
        by_month = (
            maintenance_frame.groupby(["month", "status"]).size()
            .rename("reports").reset_index()
        )
        chart = px.line(
            by_month,
            x="month",
            y="reports",
            color="status",
            markers=True,
            color_discrete_map={
                "Open": "#dc2626",
                "In Progress": "#eab308",
                "Resolved": "#16a34a",
            },
            labels={"month": "Month", "reports": "Reports"},
        )
        chart.update_layout(
            legend_title_text="",
            margin={"t": 10, "b": 10},
            font={"size": 18},
            hoverlabel={"font": {"size": 18}},
        )
        st.plotly_chart(chart, width="stretch")
    else:
        st.info("No maintenance reports yet.")


def administration_page() -> None:
    page_header(
        "Room administration", "Manage the rooms shown on the NEMSU campus map."
    )
    buildings = fetch_buildings()
    st.subheader("Campus buildings and rooms")
    st.dataframe(
        pd.DataFrame(buildings)[["code", "name", "room_count", "color"]].rename(
            columns={
                "code": "Building code",
                "name": "Building",
                "room_count": "Rooms",
                "color": "Plan color",
            }
        ),
        hide_index=True,
        width="stretch",
    )

    left, right = st.columns(2)
    with left:
        st.subheader("Add room")
        with st.form("add_room_form"):
            building_code = st.selectbox(
                "Building",
                [building["code"] for building in buildings],
                format_func=lambda code: next(
                    building["name"] for building in buildings
                    if building["code"] == code
                ),
            )
            code = st.text_input("Room code", placeholder="For example, FA-104")
            name = st.text_input("Room name", placeholder="For example, Room 4")
            room_type = st.selectbox(
                "Room type", ["Classroom", "Laboratory", "Facility", "Support"]
            )
            submitted = st.form_submit_button("Add room", type="primary")
        if submitted:
            try:
                add_room(code, name, building_code, room_type)
                st.success("Room added to the campus map.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    with right:
        st.subheader("Remove room")
        rooms = fetch_rooms()
        room_labels = {
            room["code"]: f"{room['code']} · {room['building_name']}"
            for room in rooms
        }
        room_code = st.selectbox(
            "Room to remove",
            list(room_labels),
            format_func=lambda key: room_labels[key],
        )
        st.caption("Rooms with schedule or maintenance history are retained.")
        if st.button("Remove selected room", type="secondary"):
            try:
                delete_room(room_code)
                st.success("Room removed.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))


def role_management_page(user: dict) -> None:
    page_header(
        "User roles", "Assign campus access roles to registered accounts."
    )
    if user["role"] not in ROLE_MANAGERS:
        st.error("Only administrators and maintenance personnel can update roles.")
        return

    users = fetch_users()
    if not users:
        st.info("There are no user accounts to manage.")
        return

    user_by_username = {account["username"]: account for account in users}
    username = st.selectbox(
        "Account",
        list(user_by_username),
        format_func=lambda key: (
            f"{user_by_username[key]['full_name']} · {key}"
        ),
    )
    account = user_by_username[username]
    current_role = account["role"]
    role = st.selectbox(
        "Role",
        USER_ROLES,
        index=USER_ROLES.index(current_role),
        format_func=lambda value: (
            f"{value} (default)" if value == STUDENT_ROLE else value
        ),
    )
    if st.button("Update role", type="primary", disabled=role == current_role):
        try:
            update_user_role(username, role, user["username"])
            st.success(f"Updated {account['full_name']}'s role to {role}.")
            st.rerun()
        except (PermissionError, ValueError) as exc:
            st.error(str(exc))

    st.subheader("Registered accounts")
    st.dataframe(
        pd.DataFrame(users).rename(
            columns={"username": "Username", "full_name": "Name", "role": "Role"}
        ),
        hide_index=True,
        width="stretch",
    )


def main() -> None:
    initialize_db()
    apply_styles()
    user = st.session_state.get("user")
    if user is None:
        login_page()
        return
    current_user = get_user(user["username"])
    if current_user is None:
        st.session_state.pop("user", None)
        st.rerun()
    user = {
        "username": current_user["username"],
        "full_name": current_user["full_name"],
        "role": current_user["role"],
    }
    st.session_state["user"] = user

    with st.sidebar:
        st.markdown("## NEMSU")
        st.caption("Smart Classroom Monitor")
        st.markdown(f"**{user['full_name']}**")
        st.caption(user["role"])
        st.divider()
        pages = ["Dashboard"]
        if user["role"] in FAST_MODE_ROLES:
            pages.append("Fast Mode")
        pages.extend(["Campus Map", "Scheduling", "Maintenance", "Analytics"])
        if user["role"] == ADMIN_ROLE:
            pages.append("Room Administration")
        if user["role"] in ROLE_MANAGERS:
            pages.append("User Roles")
        page = st.radio("Navigate", pages, label_visibility="collapsed")
        st.divider()
        if st.button("Sign out", width="stretch"):
            st.session_state.pop("user", None)
            st.rerun()

    if page == "Dashboard":
        dashboard(user)
    elif page == "Campus Map":
        classroom_monitoring()
    elif page == "Scheduling":
        scheduling_page(user)
    elif page == "Maintenance":
        maintenance_page(user)
    elif page == "Analytics":
        analytics_page()
    elif page == "Room Administration":
        administration_page()
    elif page == "User Roles":
        role_management_page(user)
    elif page == "Fast Mode":
        fast_mode_page(user)


if __name__ == "__main__":
    main()