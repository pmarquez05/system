import base64
from pathlib import Path

import plotly.graph_objects as go

from database import IMAGE_HEIGHT, IMAGE_WIDTH


STATUS_COLORS = {
    "Available": "#16a34a",
    "Occupied": "#dc2626",
    "Reserved": "#eab308",
    "Under Maintenance": "#64748b",
}

MAP_LABELS = {
    "ESB-DE": "301",
    "ESB-ST": "302",
    "ESB-CL": "303",
    "ESB-EL": "ComLab",
    "ESB-LIB": "Library",
    "ESB-ELIB": "E-Lib",
    "PINK-101": "GEC 1",
    "PINK-102": "GEC 2",
    "ED-101": "Edu 1",
    "ED-102": "Edu 2",
    "ED-103": "Edu 3",
    "ENG-R1": "Eng 1",
    "ENG-R2": "Eng 2",
    "ENG-R3": "Eng 3",
    "LAB-1": "Lab 1",
    "LAB-2": "Lab 2",
    "LAB-3": "Lab 3",
    "BTV-101": "BTV 1",
    "BTV-102": "BTV 2",
    "BTV-103": "BTV 3",
    "SHED-1": "Shed 1",
    "SHED-2": "Shed 2",
    "SHED-3": "Shed 3",
    "SHED-4": "Shed 4",
    "GYM-MAIN": "Main Gym",
}


def campus_map_figure(
    rooms: list[dict], map_filter: str = "New model"
) -> go.Figure:
    map_files = {
        "New model": "campus plan.jpeg",
        "Specialized": "specialized.jpg",
    }
    image_path = Path(__file__).with_name(map_files.get(map_filter, "campus plan.jpeg"))
    if not image_path.is_file():
        raise FileNotFoundError(
            f"Campus map image is missing: {image_path}. Keep it beside app.py."
        )
    image_data = base64.b64encode(image_path.read_bytes()).decode("ascii")
    codes = [room["code"] for room in rooms]
    hover_data = [
        [room["code"], room["name"], room["building_name"]] for room in rooms
    ]
    figure = go.Figure(
        go.Scatter(
            x=[room["x"] for room in rooms],
            y=[room["y"] for room in rooms],
            mode="markers+text",
            text=[MAP_LABELS.get(room["code"], room["name"]) for room in rooms],
            textposition="middle center",
            textfont={"size": 12, "color": "#10263b"},
            customdata=hover_data,
            hovertemplate=(
                "<b>%{customdata[1]}</b><br>%{customdata[2]}<br>"
                "Room ID: %{customdata[0]}<br>"
                "Click the marker to view this room<extra></extra>"
            ),
            marker={
                "size": 40,
                "color": [STATUS_COLORS.get(room["status"], "#16a34a") for room in rooms],
                "opacity": 0.92,
                "line": {"color": "white", "width": 2},
            },
            selected={"marker": {"size": 50}},
            unselected={"marker": {"opacity": 0.85}},
        )
    )
    figure.update_layout(
        height=680,
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        clickmode="event+select",
        dragmode="pan",
        showlegend=False,
        hoverlabel={"font": {"size": 18}},
        images=[
            {
                "source": f"data:image/jpeg;base64,{image_data}",
                "xref": "x",
                "yref": "y",
                "x": 0,
                "y": 0,
                "xanchor": "left",
                "yanchor": "top",
                "sizex": IMAGE_WIDTH,
                "sizey": IMAGE_HEIGHT,
                "sizing": "stretch",
                "layer": "below",
            }
        ],
        xaxis={
            "range": [0, IMAGE_WIDTH],
            "visible": False,
            "fixedrange": True,
            "constrain": "domain",
        },
        yaxis={
            "range": [IMAGE_HEIGHT, 0],
            "visible": False,
            "fixedrange": True,
            "scaleanchor": "x",
            "scaleratio": 1,
        },
    )
    return figure
