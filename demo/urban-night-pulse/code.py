from __future__ import annotations

import base64
import io
import zlib

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


DATA = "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"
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
