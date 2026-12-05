# To-Do 便签 / To-Do Sticky

Windows 桌面上的 to-do 便签，支持中英文界面。无边框，可以始终置顶，数据保存在本地。用 Python + PySide6 写成。

## 功能

- 添加、勾选完成、双击编辑、删除（选中后按 Delete 键）
- 左侧标签栏。点标签只看该标签的任务，在某个标签下新建的任务自动归入该标签。右键标签可以重命名、改颜色、删除
- 拖拽排序
- 截止时间和到期提醒。右键任务选「设置截止时间…」。到期时弹出 Windows 通知，过期任务的时间显示为红色
- 📌 始终置顶，可随时切换
- 5 种颜色主题，透明度 60% 到 100%
- 开机自启（⚙ 设置 → 开机自启）
- 最小化到系统托盘，单击托盘图标可以显示或隐藏
- 记住窗口位置和大小，同一时间只运行一个实例
- 中英文界面切换（⚙ 设置 → 语言 / Language）。默认跟随 Windows 系统语言，切换后立即生效。任务和标签名不会被翻译

## 安装和运行

需要 Python 3.9 或以上。

```bat
git clone https://github.com/qheee/Todo-sticky.git
cd Todo-sticky
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

启动有三种方式。

- 双击 `run.bat`（不弹出终端窗口）
- `.venv\Scripts\pythonw main.pyw`
- `.venv\Scripts\python main.pyw`（会显示终端，出错时方便看报错）

## 操作

| 操作 | 方式 |
| --- | --- |
| 移动窗口 | 拖动标题栏 |
| 调整大小 | 拖动右下角 |
| 新建任务 | 输入框里输入后回车 |
| 编辑任务 | 双击任务文字 |
| 截止时间 / 换标签 / 删除 | 右键任务 |
| 新建标签 | 左下角「＋ 标签」 |
| 隐藏标签栏 | 左上角 ☰ |

## 数据

数据保存在 `%APPDATA%\TodoSticky\data.json`，可以从 ⚙ →「打开数据文件夹」找到。如果文件损坏，程序会把它改名为 `data.broken.json` 保存，然后用空数据启动。

## 开机自启说明

开启后会在注册表 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` 写入一项 `TodoSticky`，用当前的 `pythonw.exe` 运行 `main.pyw`，不需要管理员权限。移动了项目文件夹或者重建了虚拟环境之后，需要关掉再重新打开这个选项。

## 测试

```bat
.venv\Scripts\pip install pytest
.venv\Scripts\python -m pytest -q
```

测试覆盖数据层和界面逻辑（以 offscreen 模式运行）。Windows 通知、注册表自启和置顶的实际效果需要在本机手动确认。

## 本机检查清单

1. 运行后窗口出现在屏幕右上角，📌 高亮，切到别的窗口时便签仍在最上层
2. 点 📌 取消置顶，其他窗口可以盖住便签
3. 给一个任务设置「1 小时后」，然后在对话框里把时间改成 1 分钟后。大约 20 秒内右下角弹出通知
4. 打开 ⚙ → 开机自启，注销后重新登录，便签自动出现
