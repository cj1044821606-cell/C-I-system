# 项目记忆

- 本项目是 `C&I 方案生成系统 v1`，当前为本地可运行版本。
- 代码结构以三层为主：`backend/` 为 FastAPI + SQLite + 计算引擎，`frontend/` 为 React + Ant Design，`desktop/src-tauri/` 为 Tauri 桌面壳。
- 模板和产物目录：`templates/` 放 Excel/PPT 模板，`runs/` 放每次运行生成的快照与结果，`output/` 放中间或导出产物。
- 后端常用命令：`cd backend` 后使用 `uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`，测试使用 `uv run pytest`。
- 前端常用命令：`cd frontend` 后使用 `npm.cmd run dev`，构建使用 `npm.cmd run build`。
- Windows PowerShell 下优先使用 `npm.cmd`，避免执行策略拦截 `npm.ps1`。
- 涉及 Excel 参考重算时，默认先确认本机 Excel COM 是否可用；不可用时不要假设重算结果真实落地。
- 修改时优先保持现有三层结构，不要把后端计算、前端展示、桌面壳配置混在一起。
