# -*- coding: utf-8 -*-
"""
Windows 桌面 9 宫格快捷启动小工具
- 窗口置顶、可拖动、可调整大小
- 3×3 格子，每格可绑定应用程序或文件夹
- 点击未绑定格子弹出添加弹窗，绑定后点击即可打开
"""

import os
import sys
import subprocess

import ctypes
from ctypes import wintypes

from PyQt5.QtWidgets import (
    QApplication,
    QWidget,
    QGridLayout,
    QToolButton,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QFileIconProvider,
    QMenu,
)
from PyQt5.QtCore import Qt, QFileInfo, QSize, pyqtSignal, QAbstractNativeEventFilter
from PyQt5.QtNetwork import QLocalServer, QLocalSocket
from PyQt5.QtGui import QFont, QIcon

from config_manager import load_bindings, save_bindings, load_toggle_hotkey_string, save_toggle_hotkey_string
from add_dialog import AddBindingDialog
from settings_dialog import HotkeySettingsDialog
from hotkey_win import (
    HOTKEY_ID,
    register_global_hotkey,
    unregister_global_hotkey,
    sequence_from_config_string,
)


# 系统图标提供者，用于获取 exe/文件夹 图标
_icon_provider = QFileIconProvider()


def get_icon_for_path(path):
    """
    根据路径获取系统图标：文件夹显示文件夹图标，应用程序显示应用自身图标。
    返回 QIcon，路径无效时返回空 QIcon。
    """
    if not path or not os.path.exists(path):
        return QIcon()
    info = QFileInfo(path)
    return _icon_provider.icon(info)


def open_path(path):
    """在 Windows 上打开文件或文件夹"""
    if not path or not os.path.exists(path):
        return False
    try:
        os.startfile(path)
        return True
    except Exception:
        try:
            subprocess.Popen(["explorer", path], shell=True)
            return True
        except Exception:
            return False


# 格子内图标统一尺寸
CELL_ICON_SIZE = 36

# 单实例通信标识（与 exe 同机多开时用于「唤起已运行实例」）
SINGLE_INSTANCE_KEY = "MyQuicker_QuickLaunch_SingleInstance_v1"

WM_HOTKEY = 0x0312


class WinHotkeyNativeFilter(QAbstractNativeEventFilter):
    """接收 WM_HOTKEY（RegisterHotKey + hWnd=NULL 时发到主线程）"""

    def __init__(self, on_hotkey):
        super().__init__()
        self._on_hotkey = on_hotkey

    def nativeEventFilter(self, event_type, message):
        try:
            et = bytes(event_type) if not isinstance(event_type, (bytes, bytearray)) else event_type
        except TypeError:
            et = event_type
        if et != b"windows_generic_MSG":
            return False, 0
        try:
            msg = wintypes.MSG.from_address(int(message))
        except (TypeError, ValueError, ctypes.ArgumentError):
            return False, 0
        if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
            self._on_hotkey()
            return True, 0
        return False, 0


class GridCell(QToolButton):
    """单个格子按钮：图标在上、文字在下；文件夹/应用分别显示系统图标；右键可清除绑定"""

    clear_requested = pyqtSignal(int)  # 请求清除绑定时发射，参数为格子索引

    def __init__(self, cell_index, path="", name="", parent=None):
        super().__init__(parent)
        self.cell_index = cell_index
        self.path = path
        self.name = name
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(80, 80)
        self.setCursor(Qt.PointingHandCursor)
        self.setIconSize(QSize(CELL_ICON_SIZE, CELL_ICON_SIZE))
        # 图标在上、文字在下，更适合 9 宫格
        self.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        font = QFont()
        font.setPointSize(9)
        self.setFont(font)
        self._update_display()

    def _update_display(self):
        """更新格子显示的文案与图标"""
        if self.name:
            # 名称过长时截断显示
            text = self.name if len(self.name) <= 8 else self.name[:6] + ".."
            self.setText(text)
            self.setToolTip(self.name)
            # 文件夹显示文件夹图标，应用显示应用图标
            self.setIcon(get_icon_for_path(self.path))
        else:
            self.setText("+ 添加")
            self.setToolTip("点击绑定应用程序或文件夹")
            self.setIcon(QIcon())  # 未绑定时不显示图标

    def set_binding(self, path, name):
        self.path = path or ""
        self.name = name or ""
        self._update_display()

    def is_bound(self):
        return bool(self.path and os.path.exists(self.path))

    def contextMenuEvent(self, event):
        """右键菜单：已绑定的格子显示「清除」"""
        if not self.path:
            event.ignore()
            return
        menu = QMenu(self)
        clear_action = menu.addAction("清除")
        action = menu.exec_(event.globalPos())
        if action == clear_action:
            self.clear_requested.emit(self.cell_index)


class MainWindow(QWidget):
    """主窗口：9 宫格、置顶、可拖动、可调整大小"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("快捷启动")
        self.setMinimumSize(320, 280)
        self.resize(360, 320)
        # 置顶
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        # 可拖动、可改变大小（默认即有；无边框时可自定义拖动）
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self.cells = []
        self._hotkey_registered = False
        self._build_ui()
        self._load_bindings()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        top = QHBoxLayout()
        top.addStretch()
        self.btn_settings = QPushButton("设置")
        self.btn_settings.setFixedWidth(72)
        self.btn_settings.setCursor(Qt.PointingHandCursor)
        self.btn_settings.clicked.connect(self._on_settings_clicked)
        top.addWidget(self.btn_settings)
        layout.addLayout(top)

        grid = QGridLayout()
        grid.setSpacing(8)

        for i in range(9):
            row, col = i // 3, i % 3
            cell = GridCell(i)
            cell.clicked.connect(self._make_click_handler(i))
            cell.clear_requested.connect(self._on_cell_clear_requested)
            self.cells.append(cell)
            grid.addWidget(cell, row, col)

        layout.addLayout(grid)

    def _on_settings_clicked(self):
        seq_str = load_toggle_hotkey_string()
        dlg = HotkeySettingsDialog(self, initial_sequence=sequence_from_config_string(seq_str))
        if dlg.exec_() != HotkeySettingsDialog.Accepted:
            return
        new_str = dlg.get_key_sequence_string()
        save_toggle_hotkey_string(new_str)
        self._apply_global_hotkey()

    def toggle_window_visibility(self):
        """
        全局快捷键 / 第二实例唤起：已正常显示则最小化；已最小化或不可见则显示并置顶激活。
        """
        if self.isMinimized():
            self.showNormal()
            self.show()
            self.raise_()
            self.activateWindow()
            return
        if self.isVisible():
            self.showMinimized()
            return
        self.show()
        self.raise_()
        self.activateWindow()

    def _apply_global_hotkey(self):
        seq = sequence_from_config_string(load_toggle_hotkey_string())
        ok = register_global_hotkey(seq)
        self._hotkey_registered = ok
        if not ok:
            # 仍注销旧键，避免残留；注册失败时热键不可用，主程序照常运行
            unregister_global_hotkey()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._hotkey_registered:
            self._apply_global_hotkey()

    def _make_click_handler(self, index):
        def handler(checked=False):
            self._on_cell_click(index)
        return handler

    def _on_cell_click(self, index):
        cell = self.cells[index]
        if cell.is_bound():
            if open_path(cell.path):
                # 启动成功后关闭工具窗口（退出应用）
                QApplication.instance().quit()
        else:
            self._show_add_dialog(index)

    def _on_cell_clear_requested(self, index):
        """右键清除：清空该格子绑定并保存配置"""
        self.cells[index].set_binding("", "")
        self._save_bindings()

    def _show_add_dialog(self, index):
        dlg = AddBindingDialog(self, cell_index=index)
        if dlg.exec_() == AddBindingDialog.Accepted:
            path = dlg.get_path()
            name = dlg.get_display_name()
            if path:
                self.cells[index].set_binding(path, name)
                self._save_bindings()

    def _load_bindings(self):
        bindings = load_bindings()
        for i, b in enumerate(bindings):
            if i < len(self.cells):
                self.cells[i].set_binding(
                    b.get("path", ""),
                    b.get("name", ""),
                )

    def _save_bindings(self):
        bindings = [
            {"key": i, "path": c.path, "name": c.name}
            for i, c in enumerate(self.cells)
        ]
        save_bindings(bindings)


def _try_activate_running_instance():
    """若已有实例在运行，通知其切换显示并退出当前进程。返回 True 表示应退出。"""
    sock = QLocalSocket()
    sock.connectToServer(SINGLE_INSTANCE_KEY)
    if not sock.waitForConnected(600):
        return False
    sock.write(b"toggle")
    sock.waitForBytesWritten(400)
    sock.disconnectFromServer()
    return True


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # 简洁风格

    if _try_activate_running_instance():
        sys.exit(0)

    server = QLocalServer()
    QLocalServer.removeServer(SINGLE_INSTANCE_KEY)
    if not server.listen(SINGLE_INSTANCE_KEY):
        sys.exit(0)

    win = MainWindow()

    def _on_ipc_toggle():
        win.toggle_window_visibility()

    def _on_server_new_connection():
        client = server.nextPendingConnection()

        def _on_ready_read():
            client.readAll()
            _on_ipc_toggle()
            client.disconnectFromServer()
            client.deleteLater()

        client.readyRead.connect(_on_ready_read)

    server.newConnection.connect(_on_server_new_connection)

    hotkey_filter = WinHotkeyNativeFilter(win.toggle_window_visibility)
    app.installNativeEventFilter(hotkey_filter)

    app.aboutToQuit.connect(unregister_global_hotkey)

    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
