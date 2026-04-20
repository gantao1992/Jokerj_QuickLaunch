# -*- coding: utf-8 -*-
"""快捷键设置弹窗"""

from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QKeySequenceEdit,
)
from PyQt5.QtGui import QKeySequence

from hotkey_win import qkeysequence_to_register_params, default_toggle_sequence


class HotkeySettingsDialog(QDialog):
    """设置全局显示/隐藏窗口的组合键，默认 Alt+2"""

    def __init__(self, parent=None, initial_sequence=None):
        super().__init__(parent)
        self.setWindowTitle("快捷键设置")
        self.setFixedSize(400, 150)
        self._seq = QKeySequence(initial_sequence) if initial_sequence else default_toggle_sequence()
        if self._seq.isEmpty():
            self._seq = default_toggle_sequence()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        tip = QLabel(
            "按下要使用的组合键（须含 Alt / Ctrl / Shift / Win 之一）。\n"
            "生效范围：窗口在前台时最小化；最小化或到后台时显示并置顶。"
        )
        tip.setWordWrap(True)
        layout.addWidget(tip)

        self.key_edit = QKeySequenceEdit(self._seq)
        # Qt 5.12+ 才有；旧版 PyQt5 无此方法
        if hasattr(self.key_edit, "setClearButtonEnabled"):
            self.key_edit.setClearButtonEnabled(True)
        layout.addWidget(self.key_edit)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_ok = QPushButton("确定")
        btn_cancel = QPushButton("取消")
        btn_ok.clicked.connect(self._on_ok)
        btn_cancel.clicked.connect(self.reject)
        btn_ok.setDefault(True)
        btn_row.addWidget(btn_ok)
        btn_row.addWidget(btn_cancel)
        layout.addLayout(btn_row)

    def _on_ok(self):
        seq = self.key_edit.keySequence()
        if seq.isEmpty():
            seq = default_toggle_sequence()
        if qkeysequence_to_register_params(seq) is None:
            from PyQt5.QtWidgets import QMessageBox

            QMessageBox.warning(
                self,
                "无效快捷键",
                "请选择可注册的组合键：需包含修饰键，且主键为数字、字母或 F1–F12。",
            )
            return
        self._seq = seq
        self.accept()

    def get_key_sequence(self):
        return QKeySequence(self._seq)

    def get_key_sequence_string(self):
        return self._seq.toString(QKeySequence.PortableText)
