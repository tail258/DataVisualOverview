# AI 可视化实验台｜比赛提交指南

这套目录只存放新生成的提交说明文档。项目源码、截图和视频继续保留在原目录，避免复制出多份内容。所有路径均相对于项目根目录。

## 你需要提交的内容

| 报名表字段 | 建议填写或上传 |
| --- | --- |
| 搭建平台 | 其他 |
| 编程语言 | Python；如果允许多选，再补 TypeScript |
| AI 参与度 | AI + 手动编码 |
| 作品分类 | 优先选择数据分析 / 数据可视化，其次开发者工具 |
| 作品描述 | 复制 [`01-作品介绍.md`](01-作品介绍.md) 中的“推荐提交版” |
| 作品访问链接 | 公开 GitHub 仓库的 HTTPS 首页地址 |
| 项目运行说明文档 | 上传 [`02-项目运行说明.md`](02-项目运行说明.md) |
| 封面图 | `docs/assets/home.png` |
| 作品快照 1 | `docs/assets/home.png` |
| 作品快照 2 | `docs/assets/workspace.png` |
| 备用演示视频 | `submission/demo-fallback.webm`，平台有视频入口时再上传 |

省份、城市、职业、年龄和邮箱属于个人信息，请你在报名页面自行填写，不放入公开仓库。

## 第一步：提交前检查

在项目根目录打开 PowerShell，执行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\submission-preflight.ps1
```

必须看到：

```text
SUBMISSION PREFLIGHT PASSED
```

该脚本会执行后端测试、前端构建、Playwright、React Doctor、提交素材检查和敏感信息扫描。若脚本失败，先不要执行 `git add`。

随后人工检查：

```powershell
Get-ChildItem -Force
```

确认没有准备上传的 `.env` 文件，也不要把真实 API Key 粘贴到 README、源码或截图中。

## 第二步：在 GitHub 创建空仓库

1. 登录 GitHub，点击右上角 `+` → `New repository`；
2. Repository name 填写 `ai-visualization-lab`；
3. Description 填写：`将自然语言分析目标转成可审核、可调参、可复现的 Python 可视化实验。`；
4. Visibility 选择 `Public`；
5. 不勾选 Add a README file；
6. `.gitignore template` 选择 `None`；
7. License 选择 `None`，因为项目中已包含 GNU AGPLv3 的 `LICENSE`；
8. 点击 `Create repository`；
9. 在 Quick setup 页面复制仓库的 HTTPS 地址。

不要使用 GitHub Pages 作为完整应用地址。Pages 只能显示静态页面，不能运行本项目的 FastAPI 和 Python 后端。

## 第三步：初始化本地 Git 仓库

本步骤由你在项目根目录执行。我没有替你初始化、提交或推送。

```powershell
git init -b main
git add .
git status --short
git diff --cached --name-only
```

在继续前检查输出：

- 不应出现 `.env`；
- 不应出现 `.venv/`；
- 不应出现 `frontend/node_modules/`；
- 不应出现 `backend/data/`；
- 不应出现 `backend/static/`；
- 不应出现 `__pycache__/`；
- 应出现 `README.md`、`LICENSE`、`frontend/`、`backend/app/`、`demo/`、`docs/assets/`、`submission/` 和 `submission-kit/`。

确认无误后创建首次提交：

```powershell
git commit -m "feat: publish AI visualization lab submission"
```

## 第四步：连接并推送 GitHub

以下命令会提示你粘贴刚才复制的 HTTPS 地址，不需要在文档中填写账号占位符：

```powershell
$repositoryUrl = Read-Host "粘贴 GitHub 仓库 HTTPS 地址"
git remote add origin $repositoryUrl
git remote -v
git push -u origin main
```

如果 GitHub 要求身份验证，按 Git Credential Manager 打开的浏览器页面登录。不要在命令行中输入 GitHub 账户密码，也不要把访问令牌写进项目文件。

## 第五步：无痕窗口验收

推送完成后，退出登录或打开浏览器无痕窗口访问仓库，逐项检查：

1. 仓库显示为 Public；
2. 根目录 README 自动显示；
3. 首页和工作台两张图片可见；
4. `submission/demo-fallback.webm` 可以打开或下载；
5. `LICENSE` 可见；
6. `.env`、本地项目数据和私人笔记不可见；
7. “Code”按钮复制出的 HTTPS 地址可以在新目录克隆。

备用视频约 2.7 MB，不需要 Git LFS。GitHub 对普通 Git 对象强制限制为 100 MB，本视频低于限制。

## 第六步：填写比赛报名表

1. 从 [`01-作品介绍.md`](01-作品介绍.md) 复制推荐提交文案；
2. 把公开仓库 HTTPS 首页地址粘贴到“作品访问链接”；
3. 上传 [`02-项目运行说明.md`](02-项目运行说明.md)；
4. 上传 `docs/assets/home.png` 作为封面和第一张快照；
5. 上传 `docs/assets/workspace.png` 作为第二张快照；
6. 根据页面要求填写个人信息；
7. 提交前再打开一次作品链接，确认不是 `404` 或 Private 仓库页面。

## 常见问题

### `git remote add origin` 提示 origin 已存在

先检查：

```powershell
git remote -v
```

如果地址就是新建仓库，不需要重复添加；直接执行 `git push -u origin main`。如果地址错误，执行：

```powershell
$repositoryUrl = Read-Host "重新粘贴正确的 GitHub 仓库 HTTPS 地址"
git remote set-url origin $repositoryUrl
```

### GitHub 页面不显示图片

确认仓库中存在：

```text
docs/assets/home.png
docs/assets/workspace.png
```

并确认根目录 `README.md` 中使用的是相对路径，而不是 `D:\...` 本机路径。

### 评委无法在线操作

这是当前提交方案的明确边界：GitHub 链接用于源码和材料展示，不代表在线运行。评委可以查看截图、视频、源码和运行说明，在可信的本地环境启动完整应用。

## 相关文件

- [`01-作品介绍.md`](01-作品介绍.md)：可直接粘贴的报名文案；
- [`02-项目运行说明.md`](02-项目运行说明.md)：报名表上传文档；
- [`03-源码与文件路径清单.md`](03-源码与文件路径清单.md)：源码、测试、截图和视频的准确路径；
- [`04-提交前核对表.md`](04-提交前核对表.md)：提交当天逐项打勾。
