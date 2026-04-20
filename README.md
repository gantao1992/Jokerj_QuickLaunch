# 9 宫格快捷启动小工具

Windows 桌面轻量工具：3×3 格子，每格可绑定本地应用程序（.exe）或文件夹，点击即可打开。窗口支持置顶、拖动、调整大小。

## 功能说明

- **窗口**：始终置顶、可拖动、可改变大小
- **主界面**：9 宫格（3×3），格子均匀、界面简洁
- **绑定**：每个格子可绑定一个 .exe 或文件夹路径；未绑定的格子显示「+ 添加」
- **添加**：点击未绑定格子 → 弹出二级弹窗 → 通过「选择应用程序」或「选择文件夹」选择路径 → 确定后完成绑定
- **打开**：点击已绑定格子，直接打开对应程序或文件夹
- **配置**：绑定信息保存在同目录下 `grid_bindings.json`，下次启动自动加载

## 环境与运行

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

（需要 Python 3.6+，依赖 PyQt5）

### 2. 运行程序

```bash
python main.py
```

启动后会出现 9 宫格主窗口，可拖动到任意位置并调整大小。

## 打包成 exe（Windows）

本机需已安装 **Python 3**。

### 方式一：一键脚本 **build_exe.bat**（推荐）

在资源管理器中双击 `build_exe.bat`，或在项目目录执行：

```bat
build_exe.bat
```

生成文件：**`dist\QuickLaunch.exe`**（单文件、无黑色控制台窗口）。需要中文文件名可自行把 exe 改名为例如 `快捷启动.exe`。

### 方式二：命令行手动打包

```bat
pip install -r requirements.txt
pip install -r requirements-build.txt
python -m PyInstaller --noconfirm --clean --onefile --windowed --name QuickLaunch --hidden-import PyQt5.sip main.py
```

如需中文输出文件名，可在 PowerShell 中执行（UTF-8）：`python -m PyInstaller ... --name "快捷启动" main.py`。

- **`--onefile`**：单个 exe，复制即可使用。
- **`--windowed`**：不显示命令行窗口。
- 打包后 **`grid_bindings.json`** 会写在 **exe 同目录**，便于备份与迁移。

首次打包会生成 `build/`、`dist/` 及 `快捷启动.spec`；不需要版本管理时可忽略（已写入 `.gitignore`）。

## 使用步骤

1. **绑定**：点击显示「+ 添加」的格子 → 在弹窗中点击「选择应用程序」选 .exe，或「选择文件夹」选目录 → 点击「确定」。
2. **打开**：点击已显示名称的格子，即可打开对应程序或文件夹。
3. **置顶**：窗口会始终在其他窗口之上，便于随时点击启动。

## 项目结构

```
├── main.py           # 程序入口与主窗口、9 宫格逻辑
├── add_dialog.py     # 添加绑定弹窗（文件/文件夹选择）
├── config_manager.py # 绑定配置的加载与保存
├── grid_bindings.json # 运行后生成的配置文件（可手动编辑）
├── build_exe.bat       # 一键打包为 dist\快捷启动.exe
├── requirements-build.txt # 打包依赖（PyInstaller）
├── requirements.txt
└── README.md
```

## 说明

- 仅支持绑定 **本地 .exe** 与 **文件夹路径**，绑定后通过系统默认方式打开。
- 若某格子绑定的路径被删除或移动，点击时可能无法打开，可重新在该格添加新绑定（需先清空或直接覆盖 `grid_bindings.json` 中对应项后重新选择）。
