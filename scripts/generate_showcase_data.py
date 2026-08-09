from __future__ import annotations

import argparse
import base64
import json
import math
import zlib
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "demo"
CITY_SEED = 2026080901
OCEAN_SEED = 2026080902

CITY_COLUMNS = [
    "timestamp",
    "district",
    "footfall",
    "spending",
    "transit",
    "rainfall",
    "event_heat",
]

OCEAN_COLUMNS = [
    "month",
    "station",
    "latitude",
    "longitude",
    "depth_m",
    "temperature_c",
    "salinity_psu",
    "dissolved_oxygen_mg_l",
    "chlorophyll_ug_l",
    "turbidity_ntu",
    "ph",
    "biodiversity_index",
    "microplastic_items_m3",
    "current_speed_m_s",
    "current_direction_deg",
]

DISTRICTS = (
    {"name": "星港艺廊", "base": 2450, "spend": 176, "transit": 0.58},
    {"name": "旧城坊", "base": 2100, "spend": 128, "transit": 0.46},
    {"name": "潮汐码头", "base": 1780, "spend": 152, "transit": 0.38},
    {"name": "中央绿轴", "base": 1920, "spend": 116, "transit": 0.62},
    {"name": "云桥商圈", "base": 2680, "spend": 208, "transit": 0.67},
    {"name": "镜湖学城", "base": 1560, "spend": 84, "transit": 0.54},
)

DEPTHS = (0, 5, 10, 20, 30, 50, 75, 100)

CITY_TEMPLATE = '''from __future__ import annotations

import base64
import io
import zlib

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


DATA = "__DATA__"
FRAME = pd.read_csv(
    io.StringIO(zlib.decompress(base64.b64decode(DATA)).decode("utf-8")),
    parse_dates=["timestamp"],
)

POSITIONS = {
    "星港艺廊": (1.6, 4.6),
    "旧城坊": (3.7, 5.3),
    "潮汐码头": (5.8, 4.2),
    "中央绿轴": (2.5, 2.6),
    "云桥商圈": (4.7, 2.4),
    "镜湖学城": (6.4, 1.5),
}


def render(params):
    time_index = max(0, min(167, int(params["time_index"])))
    district_count = max(2, min(6, int(params["district_count"])))
    timestamps = sorted(FRAME["timestamp"].unique())
    selected_time = timestamps[time_index]

    current = FRAME[FRAME["timestamp"] == selected_time].nlargest(
        district_count, "footfall"
    ).copy()
    current["x"] = current["district"].map(lambda name: POSITIONS[name][0])
    current["y"] = current["district"].map(lambda name: POSITIONS[name][1])
    largest = max(float(current["footfall"].max()), 1.0)
    current["bubble_size"] = 24 + current["footfall"] / largest * 54

    trend = FRAME.groupby("timestamp", as_index=False).agg(
        footfall=("footfall", "sum"),
        rainfall=("rainfall", "mean"),
    )
    selected_total = float(trend.loc[trend["timestamp"] == selected_time, "footfall"].iloc[0])

    figure = make_subplots(
        rows=1,
        cols=2,
        column_widths=[0.54, 0.46],
        horizontal_spacing=0.09,
        subplot_titles=("街区实时脉冲", "七日客流轨迹"),
    )

    for x0, y0, x1, y1 in (
        (0.6, 4.1, 6.9, 1.3),
        (1.0, 1.4, 6.7, 5.5),
        (0.8, 3.0, 6.8, 3.0),
        (3.1, 0.8, 3.8, 5.8),
    ):
        figure.add_shape(
            type="line",
            x0=x0,
            y0=y0,
            x1=x1,
            y1=y1,
            line={"color": "rgba(62, 86, 120, 0.16)", "width": 10},
            row=1,
            col=1,
        )

    figure.add_trace(
        go.Scatter(
            x=current["x"],
            y=current["y"],
            mode="markers+text",
            text=current["district"],
            textposition="top center",
            customdata=current[["district", "footfall", "spending", "transit", "rainfall", "event_heat"]],
            marker={
                "size": current["bubble_size"],
                "color": current["event_heat"],
                "colorscale": [[0, "#94B8C8"], [0.45, "#4D7FA1"], [1, "#E47A5A"]],
                "cmin": 0,
                "cmax": 100,
                "opacity": 0.86,
                "line": {"color": "rgba(255,255,255,0.92)", "width": 2},
                "colorbar": {"title": "活动热度", "x": 0.47, "thickness": 10},
            },
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "客流 %{customdata[1]:,.0f} 人<br>"
                "消费 ¥%{customdata[2]:,.0f}<br>"
                "交通到达 %{customdata[3]:,.0f}<br>"
                "降雨 %{customdata[4]:.1f} mm<br>"
                "活动热度 %{customdata[5]:.0f}<extra></extra>"
            ),
            showlegend=False,
        ),
        row=1,
        col=1,
    )

    figure.add_trace(
        go.Scatter(
            x=trend["timestamp"],
            y=trend["footfall"],
            mode="lines",
            line={"color": "#315D7B", "width": 3, "shape": "spline"},
            fill="tozeroy",
            fillcolor="rgba(77,127,161,0.13)",
            hovertemplate="%{x|%m-%d %H:%M}<br>全城客流 %{y:,.0f}<extra></extra>",
            showlegend=False,
        ),
        row=1,
        col=2,
    )
    figure.add_trace(
        go.Scatter(
            x=[selected_time],
            y=[selected_total],
            mode="markers",
            marker={"size": 15, "color": "#E47A5A", "line": {"color": "white", "width": 3}},
            hovertemplate="当前时刻<br>%{y:,.0f} 人<extra></extra>",
            showlegend=False,
        ),
        row=1,
        col=2,
    )

    selected_label = pd.Timestamp(selected_time).strftime("%m 月 %d 日 %H:00")
    average_rain = float(current["rainfall"].mean())
    weather_label = "降雨中" if average_rain >= 1 else "无明显降雨"
    figure.update_xaxes(visible=False, range=[0, 7.3], row=1, col=1)
    figure.update_yaxes(visible=False, range=[0.5, 6.1], row=1, col=1)
    figure.update_xaxes(title="时间", showgrid=False, row=1, col=2)
    figure.update_yaxes(title="全城客流", gridcolor="rgba(49,93,123,0.10)", row=1, col=2)
    figure.update_layout(
        title={
            "text": f"城市夜间脉冲｜{selected_label}<br><sup>{weather_label} · 展示客流最高的 {district_count} 个街区</sup>",
            "x": 0.04,
            "xanchor": "left",
        },
        height=680,
        paper_bgcolor="#F4F7FA",
        plot_bgcolor="#F4F7FA",
        font={"family": "Microsoft YaHei, sans-serif", "color": "#213547"},
        margin={"l": 34, "r": 34, "t": 105, "b": 62},
        annotations=[
            *list(figure.layout.annotations),
            {
                "text": "虚构合成数据 · 固定审核模板 · 不代表真实城市",
                "xref": "paper",
                "yref": "paper",
                "x": 0,
                "y": -0.11,
                "showarrow": False,
                "font": {"size": 12, "color": "#60758A"},
            },
        ],
    )
    return figure
'''

OCEAN_TEMPLATE = '''from __future__ import annotations

import base64
import io
import math
import zlib

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


DATA = "__DATA__"
FRAME = pd.read_csv(
    io.StringIO(zlib.decompress(base64.b64decode(DATA)).decode("utf-8"))
)


def calculate_risk(frame):
    oxygen = ((5.0 - frame["dissolved_oxygen_mg_l"]) / 5.0).clip(0, 1) * 45
    bloom = ((frame["chlorophyll_ug_l"] - 3.0) / 12.0).clip(0, 1) * 20
    turbidity = ((frame["turbidity_ntu"] - 5.0) / 35.0).clip(0, 1) * 15
    microplastic = ((frame["microplastic_items_m3"] - 40.0) / 150.0).clip(0, 1) * 15
    acidity = ((frame["ph"] - 8.1).abs() / 0.5).clip(0, 1) * 5
    return ((oxygen + bloom + turbidity + microplastic + acidity) * 2.4).clip(0, 100)


def normalize(values):
    span = float(values.max() - values.min())
    if span <= 0:
        return values * 0 + 0.5
    return (values - values.min()) / span


def render(params):
    month_index = max(1, min(12, int(params["month_index"])))
    max_depth = max(5, min(100, float(params["max_depth"])))
    risk_threshold = max(20, min(80, float(params["risk_threshold"])))
    current_scale = max(0.0, min(2.0, float(params["current_scale"])))

    view = FRAME[(FRAME["month"] == month_index) & (FRAME["depth_m"] <= max_depth)].copy()
    view["risk"] = calculate_risk(view)
    view["plot_depth"] = -view["depth_m"]

    threshold_position = risk_threshold / 100.0
    colorscale = [
        [0.0, "#1D5770"],
        [max(0.01, threshold_position - 0.01), "#82C8C4"],
        [threshold_position, "#F0B86B"],
        [1.0, "#C7524A"],
    ]

    figure = make_subplots(
        rows=2,
        cols=2,
        specs=[
            [{"type": "scene", "rowspan": 2}, {"type": "xy"}],
            [None, {"type": "heatmap"}],
        ],
        column_widths=[0.58, 0.42],
        row_heights=[0.46, 0.54],
        horizontal_spacing=0.08,
        vertical_spacing=0.14,
        subplot_titles=("三维海域剖面", "指标随深度变化", "生态风险矩阵"),
    )

    figure.add_trace(
        go.Scatter3d(
            x=view["longitude"],
            y=view["latitude"],
            z=view["plot_depth"],
            mode="markers",
            customdata=view[[
                "station",
                "depth_m",
                "temperature_c",
                "dissolved_oxygen_mg_l",
                "chlorophyll_ug_l",
                "turbidity_ntu",
                "biodiversity_index",
                "microplastic_items_m3",
                "risk",
            ]],
            marker={
                "size": 4.5 + view["chlorophyll_ug_l"].clip(upper=15) * 0.45,
                "color": view["risk"],
                "colorscale": colorscale,
                "cmin": 0,
                "cmax": 100,
                "opacity": 0.82,
                "line": {"color": "rgba(230,247,250,0.48)", "width": 0.6},
                "colorbar": {"title": "风险", "x": 0.49, "thickness": 10, "len": 0.7},
            },
            hovertemplate=(
                "<b>%{customdata[0]}</b> · %{customdata[1]:.0f} m<br>"
                "水温 %{customdata[2]:.1f} °C<br>"
                "溶氧 %{customdata[3]:.2f} mg/L<br>"
                "叶绿素 %{customdata[4]:.2f} μg/L<br>"
                "浊度 %{customdata[5]:.1f} NTU<br>"
                "多样性 %{customdata[6]:.2f}<br>"
                "微塑料 %{customdata[7]:.0f} items/m³<br>"
                "综合风险 %{customdata[8]:.0f}<extra></extra>"
            ),
            showlegend=False,
        ),
        row=1,
        col=1,
    )

    surface = view[view["depth_m"] == view["depth_m"].min()].copy()
    angles = surface["current_direction_deg"].map(math.radians)
    if current_scale > 0:
        figure.add_trace(
            go.Cone(
                x=surface["longitude"],
                y=surface["latitude"],
                z=[1.5] * len(surface),
                u=surface["current_speed_m_s"] * angles.map(math.cos) * current_scale,
                v=surface["current_speed_m_s"] * angles.map(math.sin) * current_scale,
                w=[0.0] * len(surface),
                anchor="tail",
                colorscale=[[0, "#B7E7EA"], [1, "#EDF7C5"]],
                showscale=False,
                sizemode="absolute",
                sizeref=0.17,
                hovertemplate="洋流向量<extra></extra>",
                name="洋流",
            ),
            row=1,
            col=1,
        )

    profile = view.groupby("depth_m", as_index=False).agg(
        temperature_c=("temperature_c", "mean"),
        dissolved_oxygen_mg_l=("dissolved_oxygen_mg_l", "mean"),
        chlorophyll_ug_l=("chlorophyll_ug_l", "mean"),
    )
    for field, label, color in (
        ("temperature_c", "水温", "#F2A65A"),
        ("dissolved_oxygen_mg_l", "溶氧", "#77C9D4"),
        ("chlorophyll_ug_l", "叶绿素", "#A7D17C"),
    ):
        figure.add_trace(
            go.Scatter(
                x=normalize(profile[field]),
                y=-profile["depth_m"],
                mode="lines+markers",
                name=label,
                customdata=profile[field],
                line={"color": color, "width": 2.5, "shape": "spline"},
                marker={"size": 7},
                hovertemplate=f"{label} %{{customdata:.2f}}<br>深度 %{{y:.0f}} m<extra></extra>",
            ),
            row=1,
            col=2,
        )

    matrix = view.pivot_table(
        index="station",
        columns="depth_m",
        values="risk",
        aggfunc="mean",
    )
    figure.add_trace(
        go.Heatmap(
            z=matrix.values,
            x=[f"{value:g}m" for value in matrix.columns],
            y=matrix.index,
            zmin=0,
            zmax=100,
            colorscale=colorscale,
            showscale=False,
            hovertemplate="%{y} · %{x}<br>风险 %{z:.0f}<extra></extra>",
        ),
        row=2,
        col=2,
    )

    events = []
    if month_index in {3, 4, 5}:
        events.append("春季藻华")
    if month_index in {7, 8, 9}:
        events.append("夏季缺氧")
    if month_index in {6, 7}:
        events.append("暴雨径流")
    event_label = "、".join(events) if events else "季节基线"
    high_risk = int((view["risk"] >= risk_threshold).sum())

    figure.update_xaxes(
        title="归一化指标",
        range=[-0.05, 1.05],
        gridcolor="rgba(190,225,232,0.13)",
        row=1,
        col=2,
    )
    figure.update_yaxes(title="深度（m）", gridcolor="rgba(190,225,232,0.13)", row=1, col=2)
    figure.update_xaxes(title="深度层", row=2, col=2)
    figure.update_yaxes(title="观测站", row=2, col=2)
    figure.update_layout(
        title={
            "text": (
                f"近海生态剖面｜{month_index} 月 · {event_label}<br>"
                f"<sup>最大深度 {max_depth:g} m · 风险阈值 {risk_threshold:g} · "
                f"高风险观测点 {high_risk}</sup>"
            ),
            "x": 0.035,
            "xanchor": "left",
        },
        height=790,
        paper_bgcolor="#102B38",
        plot_bgcolor="#102B38",
        font={"family": "Microsoft YaHei, sans-serif", "color": "#DCEEF1"},
        legend={"orientation": "h", "x": 0.64, "y": 0.98, "bgcolor": "rgba(0,0,0,0)"},
        margin={"l": 38, "r": 34, "t": 108, "b": 58},
        scene={
            "xaxis": {"title": "经度", "backgroundcolor": "#143846", "gridcolor": "#315868"},
            "yaxis": {"title": "纬度", "backgroundcolor": "#143846", "gridcolor": "#315868"},
            "zaxis": {"title": "深度（m）", "backgroundcolor": "#0E2530", "gridcolor": "#315868"},
            "camera": {"eye": {"x": 1.45, "y": 1.55, "z": 0.9}},
            "aspectmode": "manual",
            "aspectratio": {"x": 1.25, "y": 0.9, "z": 0.95},
        },
        annotations=[
            *list(figure.layout.annotations),
            {
                "text": "虚构合成数据 · 固定审核模板 · 不代表真实海域观测",
                "xref": "paper",
                "yref": "paper",
                "x": 0,
                "y": -0.075,
                "showarrow": False,
                "font": {"size": 12, "color": "#8CB1BC"},
            },
        ],
    )
    return figure
'''


def gaussian(value: float, center: float, width: float) -> float:
    return math.exp(-((value - center) ** 2) / width)


def clamp(value: float, minimum: float, maximum: float) -> float:
    return min(maximum, max(minimum, value))


def generate_city_frame() -> pd.DataFrame:
    rng = np.random.default_rng(CITY_SEED)
    timestamps = pd.date_range("2026-08-03", periods=7 * 24, freq="h")
    rows: list[dict[str, Any]] = []

    for timestamp in timestamps:
        day_index = int((timestamp - timestamps[0]).days)
        hour = timestamp.hour
        weekend = timestamp.dayofweek >= 5
        evening = gaussian(hour, 20.5, 14.0)
        lunch = gaussian(hour, 12.5, 10.0)
        late_night = gaussian(hour if hour < 5 else hour - 24, 1.0, 7.0)
        activity_curve = 0.10 + evening + 0.30 * lunch + 0.24 * late_night
        weekend_factor = 1.24 if weekend else 1.0

        storm_strength = 0.0
        if day_index == 2 and 17 <= hour <= 23:
            storm_strength = gaussian(hour, 20.0, 6.0)
        shower_strength = 0.0
        if day_index == 4 and 14 <= hour <= 18:
            shower_strength = 0.35 * gaussian(hour, 16.0, 4.0)
        city_rainfall = 18.0 * storm_strength + 5.0 * shower_strength

        for district_index, district in enumerate(DISTRICTS):
            event_heat = 8.0 + 28.0 * evening
            if district["name"] == "星港艺廊" and day_index == 5 and 18 <= hour <= 23:
                event_heat += 62.0 * gaussian(hour, 21.0, 9.0)
            event_heat += rng.normal(0, 2.0)
            event_heat = clamp(event_heat, 0.0, 100.0)

            rainfall = max(0.0, city_rainfall * (0.92 + district_index * 0.025))
            rain_drag = 1.0 - min(0.46, rainfall / 45.0)
            event_lift = 1.0 + event_heat / 135.0
            expected_footfall = (
                float(district["base"])
                * activity_curve
                * weekend_factor
                * rain_drag
                * event_lift
            )
            footfall = round(max(0, expected_footfall + rng.normal(0, district["base"] * 0.035)))

            transit_weather_lift = 1.0 + min(rainfall / 70.0, 0.22)
            transit = round(
                max(
                    0,
                    footfall * float(district["transit"]) * transit_weather_lift
                    + rng.normal(0, 35),
                )
            )
            spending = round(
                max(
                    0,
                    footfall
                    * float(district["spend"])
                    * (0.72 + 0.28 * evening)
                    * (1.0 + event_heat / 360.0)
                    + rng.normal(0, 8_000),
                )
            )

            rows.append(
                {
                    "timestamp": timestamp.strftime("%Y-%m-%dT%H:%M:%S"),
                    "district": district["name"],
                    "footfall": footfall,
                    "spending": spending,
                    "transit": transit,
                    "rainfall": round(rainfall, 2),
                    "event_heat": round(event_heat, 2),
                }
            )

    return pd.DataFrame(rows, columns=CITY_COLUMNS).sort_values(
        ["timestamp", "district"], ignore_index=True
    )


def station_definitions() -> list[dict[str, float | str]]:
    stations: list[dict[str, float | str]] = []
    for row in range(3):
        for column in range(4):
            index = row * 4 + column + 1
            stations.append(
                {
                    "name": f"澄湾-{index:02d}",
                    "latitude": 29.72 + row * 0.115 + column * 0.012,
                    "longitude": 122.08 + column * 0.105 + row * 0.018,
                    "nearshore": 1.0 - column / 3.0,
                    "exposure": 0.72 + row * 0.12 + column * 0.05,
                }
            )
    return stations


def generate_ocean_frame() -> pd.DataFrame:
    rng = np.random.default_rng(OCEAN_SEED)
    rows: list[dict[str, Any]] = []

    for month in range(1, 13):
        seasonal_heat = math.sin((month - 4.0) * 2.0 * math.pi / 12.0)
        spring_bloom = gaussian(month, 4.0, 1.8)
        summer_hypoxia = gaussian(month, 8.0, 2.4)
        storm_runoff = gaussian(month, 6.5, 0.75)

        for station in station_definitions():
            nearshore = float(station["nearshore"])
            exposure = float(station["exposure"])

            for depth in DEPTHS:
                depth_ratio = depth / 100.0
                surface_influence = math.exp(-depth / 24.0)

                temperature = (
                    18.7
                    + 7.3 * seasonal_heat * math.exp(-depth / 52.0)
                    - 0.047 * depth
                    + rng.normal(0, 0.28)
                )
                salinity = (
                    31.8
                    + 1.7 * (1.0 - nearshore)
                    + 0.010 * depth
                    - 4.0 * storm_runoff * nearshore * surface_influence
                    + rng.normal(0, 0.14)
                )
                chlorophyll = (
                    0.85
                    + 1.55 * nearshore * surface_influence
                    + 11.5 * spring_bloom * (0.45 + 0.55 * nearshore) * surface_influence
                    + rng.normal(0, 0.22)
                )
                hypoxia_loss = 4.8 * summer_hypoxia * (depth_ratio**1.15) * (0.75 + 0.25 * nearshore)
                dissolved_oxygen = (
                    8.9
                    - 0.105 * max(temperature - 14.0, 0.0)
                    - 0.017 * depth
                    - hypoxia_loss
                    + 0.16 * chlorophyll * surface_influence
                    + rng.normal(0, 0.18)
                )
                turbidity = (
                    1.6
                    + 4.8 * nearshore
                    + 0.012 * depth
                    + 34.0 * storm_runoff * nearshore * surface_influence
                    + rng.normal(0, 0.45)
                )
                microplastic = (
                    10.0
                    + 48.0 * nearshore
                    + 0.15 * depth
                    + 142.0 * storm_runoff * nearshore * surface_influence
                    + rng.normal(0, 4.5)
                )
                ph = (
                    8.18
                    - 0.0014 * depth
                    - 0.10 * summer_hypoxia * depth_ratio
                    - 0.045 * storm_runoff * nearshore
                    + rng.normal(0, 0.018)
                )

                temperature = clamp(temperature, 4.0, 31.0)
                salinity = clamp(salinity, 22.0, 38.0)
                dissolved_oxygen = clamp(dissolved_oxygen, 0.25, 12.0)
                chlorophyll = clamp(chlorophyll, 0.12, 26.0)
                turbidity = clamp(turbidity, 0.3, 90.0)
                ph = clamp(ph, 7.15, 8.6)
                microplastic = clamp(microplastic, 0.0, 420.0)

                biodiversity = (
                    0.88
                    - 0.028 * abs(temperature - 18.0)
                    - 0.16 * max(0.0, 3.2 - dissolved_oxygen) / 3.2
                    - 0.08 * turbidity / 45.0
                    - 0.06 * microplastic / 220.0
                    + rng.normal(0, 0.018)
                )
                biodiversity = clamp(biodiversity, 0.08, 0.96)

                current_speed = clamp(
                    0.20
                    + 0.21 * (1.0 - nearshore)
                    + 0.13 * exposure
                    + 0.07 * math.sin(month * math.pi / 6.0)
                    + rng.normal(0, 0.025),
                    0.05,
                    1.2,
                )
                current_direction = (
                    38.0
                    + month * 16.0
                    + nearshore * 22.0
                    + exposure * 11.0
                    + rng.normal(0, 7.0)
                ) % 360.0

                rows.append(
                    {
                        "month": month,
                        "station": station["name"],
                        "latitude": round(float(station["latitude"]), 4),
                        "longitude": round(float(station["longitude"]), 4),
                        "depth_m": depth,
                        "temperature_c": round(temperature, 2),
                        "salinity_psu": round(salinity, 2),
                        "dissolved_oxygen_mg_l": round(dissolved_oxygen, 2),
                        "chlorophyll_ug_l": round(chlorophyll, 2),
                        "turbidity_ntu": round(turbidity, 2),
                        "ph": round(ph, 3),
                        "biodiversity_index": round(biodiversity, 3),
                        "microplastic_items_m3": round(microplastic, 2),
                        "current_speed_m_s": round(current_speed, 3),
                        "current_direction_deg": round(current_direction, 2),
                    }
                )

    return pd.DataFrame(rows, columns=OCEAN_COLUMNS).sort_values(
        ["month", "station", "depth_m"], ignore_index=True
    )


def write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def embed_csv(template: str, frame: pd.DataFrame) -> str:
    csv_bytes = frame.to_csv(index=False, lineterminator="\n").encode("utf-8")
    encoded = base64.b64encode(zlib.compress(csv_bytes, level=9)).decode("ascii")
    return template.replace("__DATA__", encoded)


def write_demo_data(
    output_root: Path,
    demo_name: str,
    frame: pd.DataFrame,
    metadata: dict[str, Any],
) -> None:
    directory = output_root / demo_name
    directory.mkdir(parents=True, exist_ok=True)
    frame.to_csv(directory / "data.csv", index=False, lineterminator="\n")
    write_json(directory / "metadata.json", metadata)


def generate_all(output_root: Path) -> None:
    city = generate_city_frame()
    ocean = generate_ocean_frame()

    write_demo_data(
        output_root,
        "urban-night-pulse",
        city,
        {
            "title": "城市夜间脉冲",
            "synthetic": True,
            "row_count": len(city),
            "primary_key": ["timestamp", "district"],
            "fields": CITY_COLUMNS,
            "story": "七天夜间活动、降雨、客流、消费与交通的联动。",
        },
    )
    city_directory = output_root / "urban-night-pulse"
    (city_directory / "code.py").write_text(
        embed_csv(CITY_TEMPLATE, city),
        encoding="utf-8",
    )
    write_json(
        city_directory / "parameters.json",
        [
            {
                "name": "time_index",
                "label": "时间",
                "min_value": 0,
                "max_value": 167,
                "step": 1,
                "default_value": 140,
            },
            {
                "name": "district_count",
                "label": "显示街区数量",
                "min_value": 2,
                "max_value": 6,
                "step": 1,
                "default_value": 6,
            },
        ],
    )
    write_demo_data(
        output_root,
        "coastal-ecology",
        ocean,
        {
            "title": "近海生态剖面",
            "synthetic": True,
            "row_count": len(ocean),
            "primary_key": ["month", "station", "depth_m"],
            "fields": OCEAN_COLUMNS,
            "events": ["spring_algal_bloom", "summer_hypoxia", "storm_runoff"],
            "story": "十二个月近海水体的季节变化与三类连续生态事件。",
        },
    )
    ocean_directory = output_root / "coastal-ecology"
    (ocean_directory / "code.py").write_text(
        embed_csv(OCEAN_TEMPLATE, ocean),
        encoding="utf-8",
    )
    write_json(
        ocean_directory / "parameters.json",
        [
            {
                "name": "month_index",
                "label": "月份",
                "min_value": 1,
                "max_value": 12,
                "step": 1,
                "default_value": 8,
            },
            {
                "name": "max_depth",
                "label": "最大深度（m）",
                "min_value": 5,
                "max_value": 100,
                "step": 5,
                "default_value": 100,
            },
            {
                "name": "risk_threshold",
                "label": "风险阈值",
                "min_value": 20,
                "max_value": 80,
                "step": 5,
                "default_value": 55,
            },
            {
                "name": "current_scale",
                "label": "洋流显示强度",
                "min_value": 0,
                "max_value": 2,
                "step": 0.1,
                "default_value": 1,
            },
        ],
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="生成公网安全版固定演示数据")
    parser.add_argument(
        "--output-root",
        type=Path,
        default=DEFAULT_OUTPUT_ROOT,
        help="演示目录根路径，默认写入仓库 demo 目录",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    generate_all(args.output_root.resolve())
    print(f"Showcase data generated at: {args.output_root.resolve()}")


if __name__ == "__main__":
    main()
