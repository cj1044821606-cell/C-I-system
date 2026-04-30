# C&I 方案系统 v1

当前仓库已经具备一版可运行的本地系统骨架：

- `backend/`：FastAPI、本地 SQLite、程序化计算引擎、Excel/PV 适配层
- `frontend/`：React + Ant Design 输入页和结果页
- `desktop/src-tauri/`：Tauri 桌面壳配置骨架
- `templates/`：Excel / PPT 基准模板
- `runs/`：每次运行生成的输入快照、结果包、Excel 参考文件、PV 图片

## 当前能力

已落地：

- 固定输入模型 `ProjectInput`
- 模块化计算引擎：`build_cost / revenue / cost / depreciation / tax / profit / cashflow / sensitivity / report_builder`
- 项目、版本、运行、结果读取 API
- `SQLite + runs/` 本地版本归档
- Excel 输入映射、真实 Excel 重算、参考结果提取、comparison report
- Global Solar Atlas 自动化截图
- 中英切换 UI

当前仍在持续完善：

- `cost / tax / profit / sensitivity` 与 Excel 的进一步收敛
- Tauri 桌面包编译验证
- 二期 PPT 模板自动填充

## 本地运行

### 后端

```powershell
cd backend
uv sync
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

说明：

- 默认会尝试通过本机 Excel COM 子进程对参考工作簿做真实重算
- 如果当前机器没有安装 Excel，或 COM 重算失败，系统会自动回退到“未重算参考”模式，并在运行日志里说明原因

### 前端

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

## 验证

后端测试：

```powershell
cd backend
uv run pytest
```

前端构建：

```powershell
cd frontend
npm.cmd run build
```

## 说明

如果当前机器没有安装 Rust / cargo，`desktop/src-tauri/` 仍然只能作为配置骨架，暂时无法在本机完成 Tauri 打包验证。
