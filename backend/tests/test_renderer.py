from __future__ import annotations

from app.renderer import render_project_code


def test_render_html():
    rendered = render_project_code(
        "def render(params): return f'<strong>{params[\"count\"]}</strong>'",
        {"count": 7},
    )
    assert rendered.error is None
    assert rendered.html is not None
    assert "<strong>7</strong>" in rendered.html


def test_render_matplotlib():
    code = """
import matplotlib.pyplot as plt

def render(params):
    figure, axis = plt.subplots()
    axis.plot([0, 1], [0, params["height"]])
    return figure
"""
    rendered = render_project_code(code, {"height": 3})
    assert rendered.error is None
    assert rendered.html is not None
    assert "<svg" in rendered.html


def test_render_matplotlib_chinese_text():
    code = """
import matplotlib.pyplot as plt

def render(params):
    figure, axis = plt.subplots()
    axis.plot([-1, 0, 1], [1, params["height"], 1])
    axis.set_title("中文标题渲染检查")
    axis.set_xlabel("时间")
    axis.set_ylabel("数值")
    return figure
"""
    rendered = render_project_code(code, {"height": 3})
    assert rendered.error is None
    assert rendered.html is not None
    assert "<svg" in rendered.html


def test_render_error_is_readable():
    rendered = render_project_code("raise ValueError('无效数据')", {})
    assert rendered.html is None
    assert rendered.error is not None
    assert "无效数据" in rendered.error
