<div align="center">

# AI 可视化实验台

用 Python 代码生成可交互调参的数据可视化工作台。  
适合统计图、生物信息图、地理图、复杂 Matplotlib/Plotly/Folium 图形的本地整理、复现与展示。

<p>
  <a href="http://127.0.0.1:8000">
    <img alt="Open local website" src="https://img.shields.io/badge/Open-Local%20Website-385F86?style=for-the-badge">
  </a>
  <img alt="License AGPL-3.0" src="https://img.shields.io/badge/License-AGPL--3.0-385F86?style=for-the-badge">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-1F2D44?style=for-the-badge">
  <img alt="React" src="https://img.shields.io/badge/React-19-385F86?style=for-the-badge">
</p>

> 说明：上面的打开按钮指向本机地址 `http://127.0.0.1:8000`。  
> 公开在线访问需要后续把 FastAPI 后端部署到云服务器；GitHub Pages 只能托管静态页面，不能直接运行本项目的 Python 后端。

</div>

---

## 项目定位

可视化实验台不是数据清洗工具，而是一个“代码 + 参数 + 即时渲染”的展示环境：

- 导入一段可信的 Python 可视化代码；
- 声明影响图形的数值参数、最小值、最大值、步长和初始值；
- 页面自动生成滑块和数值输入框；
- 调参后即时重新渲染可视化结果；
- 每个导入项目独立存储，像侧边栏会话一样切换、重命名、置顶和删除。

当前参赛版采用石墨黑、冷白与钴蓝的科学仪器视觉：首页负责建立任务感，工作台负责把代码、参数和结果放在同一条可复现链路上。

## 参赛版一眼理解

![AI 可视化实验台首页](docs/assets/home.png)

AI 可视化实验台把一次分析拆成四个可检查的动作：

- **多方案推荐**：先比较分析视角，再决定图表类型，而不是直接接受单一生成结果；
- **人工审核**：代码、参数和 AST 安全报告在运行前公开展示；
- **实时调参**：数值型参数通过滑块或输入框驱动独立 Python 子进程重绘；
- **按需解读**：用户确认结果后再请求 AI 解释参数变化，不在拖动过程中自动调用模型。

<img width="1912" height="1013" alt="image" src="https://github.com/user-attachments/assets/2991b484-1dc4-45e1-ad9a-2a24526de4f4" />

> 安全边界：模型只负责推荐、生成和解释；本地代码仍需人工确认，并在独立子进程与 20 秒超时链路中运行。项目面向本地或受信任用户，不提供公网匿名执行。

## 30 秒公网安全演示

当模型服务不可用或评审时间有限时，可以直接载入两套公网安全固定项目：

```powershell
.\启动参数视界.bat
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo\prepare-demo.ps1
```

第二条命令请在服务启动完成后从另一个终端执行。之后打开“公网演示｜城市夜间脉冲”或“公网演示｜近海生态剖面”，调节参数并观察图表联动。

完整的正常、模型失败和断网路径见 [`demo/README.md`](demo/README.md)。

## AI 创建可视化

参赛版新增“AI 创建可视化”入口。用户填写字段说明、分析目的和可选的 CSV/JSON 样例数据后，模型先推荐 2～4 个图表方案；只有用户选中方案后才生成 `render(params)` 代码和数值型参数草稿。

生成代码始终停留在审核页：可以编辑代码和参数，并查看 AST 静态安全检查结果。只有用户点击“确认创建并运行”后，项目才会写入本地并进入原有的独立子进程、20 秒超时和 iframe 渲染链路。调参后可点击“AI 解读”获取参数变化的解释；该调用不会在拖动滑块时自动发生。

### 配置模型服务

将 [`.env.example`](.env.example) 中的变量配置到后端启动进程环境。模型客户端使用 OpenAI 兼容的 Chat Completions 协议，业务层不绑定具体供应商；`DASHSCOPE_API_KEY` 可作为 `AI_API_KEY` 的兼容回退值。请使用服务商控制台给出的实际兼容地址和模型名。

```text
AI_API_KEY=你的服务端密钥
AI_BASE_URL=https://你的兼容服务地址/v1
AI_MODEL=你的模型名称
AI_REQUEST_TIMEOUT_SECONDS=60
```

不要把 API Key 写入前端、`backend/data/`、项目代码或 Git 仓库。AI 草稿经静态检查、人工审核、独立子进程和超时保护后仍不构成操作系统级安全沙箱；参赛版本应仅面向本地或受信任用户。

## 快速启动

Windows 用户可以直接双击：

```text
启动参数视界.bat
```

首次启动会自动创建 Python 虚拟环境、安装依赖、构建前端。看到下面地址后，在浏览器打开：

```text
http://127.0.0.1:8000
```

停止网站：关闭启动窗口，或在窗口中按 `Ctrl+C`。

## 手动启动

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Push-Location frontend
npm install
npm run build
Pop-Location
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## 导入代码规范

推荐让代码定义一个 `render(params)` 函数。`params` 是当前参数值字典，函数需要返回 Matplotlib Figure、Plotly Figure、Bokeh/Folium/Altair 对象或 HTML 字符串。

```python
import matplotlib.pyplot as plt

def render(params):
    figure, axis = plt.subplots()
    axis.plot([0, 1], [0, params["height"]])
    axis.set_title(f"当前高度：{params['height']}")
    return figure
```

也支持使用全局变量 `PARAMS` 和 `result`：

```python
import plotly.express as px

result = px.scatter(
    x=[1, 2, 3],
    y=[PARAMS["scale"], PARAMS["scale"] * 2, PARAMS["scale"] * 3],
)
```

参数定义示例：

```json
[
  {
    "name": "height",
    "label": "高度",
    "min_value": 0,
    "max_value": 100,
    "step": 1,
    "default_value": 50
  }
]
```

参数要求：

- `name` 必须是合法 Python 变量名；
- `label` 是页面显示名；
- `max_value` 必须大于 `min_value`；
- `step` 必须大于 0；
- `default_value` 必须位于最小值和最大值之间；
- 当前参数控件主要面向数值型参数。

## 当前支持的可视化对象

- Matplotlib / Seaborn
- Plotly
- Altair
- Bokeh
- Folium
- HTML 字符串
- 实现 `_repr_html_()` 的其他对象

## 项目数据存储

项目名称、代码和参数定义保存在：

```text
backend/data/projects/
```

每个项目是一个独立文件夹：

```text
backend/data/projects/
  <项目id>/
    metadata.json
    code.py
    parameters.json
```

旧版 `backend/data/projects.db` 会在启动时自动迁移到文件夹版；迁移后旧数据库文件会保留为备份。  
需要备份时，停止网站后复制整个 `backend/data/projects/` 文件夹即可。

> `backend/data/` 默认不会提交到 GitHub，避免把个人实验数据、导入代码或本地结果误传到公开仓库。

## 安全边界

导入的 Python 代码会在本机执行，并能够访问当前用户有权访问的文件。  
本项目使用独立子进程和 20 秒超时来处理卡死代码，但这不是操作系统级安全沙箱。

请只导入你自己编写或确认可信的代码。公开贡献时，本仓库采用 Pull Request 审核流程，不建议让陌生人在公网网站上直接上传并执行 Python 代码。

贡献的可视化代码不得包含：

- 删除、移动、覆盖本地文件的行为；
- `subprocess`、`os.system`、`eval`、`exec` 等高风险执行入口；
- 未说明用途的网络请求；
- 读取密钥、环境变量、浏览器数据、用户目录隐私文件的行为；
- 自动下载或运行外部脚本的行为。

## 贡献方式

欢迎提交新的可视化示例、参数改进、界面优化和文档修正。推荐流程：

1. Fork 本仓库；
2. 新建分支，例如 `feat/radial-chart-example`；
3. 提交 Pull Request；
4. 等待自动检查和维护者审核；
5. 只有仓库维护者合并后，代码才会进入主分支。

建议提交信息格式：

```text
feat: 添加环形挥发物浓度图示例
fix: 修复中文标题字体渲染
docs: 补充可视化代码提交规范
style: 调整科学仪器视觉细节
test: 增加项目文件夹存储测试
```

提交可视化代码时，请在 PR 中说明：

- 图形用途和领域；
- 使用了哪些库；
- 参数名称、范围、步长和初始值；
- 是否包含外部数据；
- 是否需要额外字体、文件或网络资源。

## 分支和权限建议

为了保证“任何人可以贡献，但只有维护者可以合并”，建议在 GitHub 仓库设置中开启：

- 保护 `main` 分支；
- 禁止直接推送到 `main`；
- 要求 Pull Request 后才能合并；
- 要求至少 1 个维护者审核；
- 启用 CODEOWNERS 审核；
- 要求 CI 检查通过。

仓库中已包含 `.github/CODEOWNERS` 和 Pull Request 模板，方便后续配合分支保护使用。

## 本地检查

后端测试：

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -v
```

前端构建：

```powershell
npm --prefix frontend run build
```

端到端测试：

```powershell
npm --prefix frontend run test:e2e
```

## 许可证

本项目采用 [GNU Affero General Public License v3.0](LICENSE)（AGPL-3.0-only）。允许使用、修改和商用；分发修改版或通过网络提供修改版服务时，须按同一许可证公开对应完整源码、保留版权与许可证声明，并标注所作修改。
