import pandas as pd
import plotly.express as px


ROWS = [
    {"month": "2026-01", "category": "数码", "sales": 12000, "profit": 1800},
    {"month": "2026-01", "category": "家居", "sales": 8600, "profit": 1200},
    {"month": "2026-01", "category": "办公", "sales": 6200, "profit": 760},
    {"month": "2026-02", "category": "数码", "sales": 12800, "profit": 1950},
    {"month": "2026-02", "category": "家居", "sales": 9000, "profit": 1260},
    {"month": "2026-02", "category": "办公", "sales": 6500, "profit": 810},
    {"month": "2026-03", "category": "数码", "sales": 12400, "profit": 1860},
    {"month": "2026-03", "category": "家居", "sales": 9600, "profit": 1340},
    {"month": "2026-03", "category": "办公", "sales": 6800, "profit": 850},
    {"month": "2026-04", "category": "数码", "sales": 13800, "profit": 2150},
    {"month": "2026-04", "category": "家居", "sales": 9300, "profit": 1290},
    {"month": "2026-04", "category": "办公", "sales": 7200, "profit": 910},
    {"month": "2026-05", "category": "数码", "sales": 14500, "profit": 2280},
    {"month": "2026-05", "category": "家居", "sales": 10100, "profit": 1430},
    {"month": "2026-05", "category": "办公", "sales": 7000, "profit": 880},
    {"month": "2026-06", "category": "数码", "sales": 15300, "profit": 2460},
    {"month": "2026-06", "category": "家居", "sales": 10800, "profit": 1550},
    {"month": "2026-06", "category": "办公", "sales": 7600, "profit": 980},
]


def render(params):
    frame = pd.DataFrame(ROWS)
    top_n = int(params["top_n"])
    smooth_window = int(params["smooth_window"])
    categories = frame.groupby("category")["sales"].sum().nlargest(top_n).index
    view = frame[frame["category"].isin(categories)].copy()
    view["trend"] = view.groupby("category")["sales"].transform(
        lambda values: values.rolling(smooth_window, min_periods=1).mean()
    )
    figure = px.line(
        view,
        x="month",
        y="trend",
        color="category",
        markers=True,
        title="销售趋势｜离线演示数据",
        labels={"month": "月份", "trend": "销售额", "category": "类别"},
    )
    figure.update_layout(template="plotly_white", hovermode="x unified")
    return figure
