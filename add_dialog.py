# -*- coding: utf-8 -*-
"""添加绑定弹窗：选择应用程序或文件夹"""

import os
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLineEdit,
    QLabel,
    QFileDialog,
)
from PyQt5.QtCore import Qt


class AddBindingDialog(QDialog):
    """二级弹窗：通过文件选择器选择 .exe 或文件夹并绑定到格子"""

    def __init__(self, parent=None, cell_index=0):
        super().__init__(parent)
        self.cell_index = cell_index
        self.selected_path = ""
        self.setWindowTitle("添加快捷方式")
        self.setFixedSize(420, 140)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # 路径显示
        path_label = QLabel("已选择路径：")
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("请选择应用程序或文件夹")
        self.path_edit.setReadOnly(True)
        layout.addWidget(path_label)
        layout.addWidget(self.path_edit)

        # 按钮行：选择应用 | 选择文件夹 | 确定 | 取消
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        self.btn_app = QPushButton("选择应用程序")
        self.btn_folder = QPushButton("选择文件夹")
        self.btn_ok = QPushButton("确定")
        self.btn_cancel = QPushButton("取消")

        self.btn_app.clicked.connect(self._on_select_app)
        self.btn_folder.clicked.connect(self._on_select_folder)
        self.btn_ok.clicked.connect(self._on_confirm)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_ok.setDefault(True)
        self.btn_ok.setAutoDefault(True)

        btn_layout.addWidget(self.btn_app)
        btn_layout.addWidget(self.btn_folder)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)
        layout.addLayout(btn_layout)

    def _on_select_app(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "选择应用程序",
            "",
            "可执行文件 (*.exe);;所有文件 (*.*)",
        )
        if path:
            self.selected_path = path
            self.path_edit.setText(path)

    def _on_select_folder(self):
        path = QFileDialog.getExistingDirectory(self, "选择文件夹", "")
        if path:
            self.selected_path = path
            self.path_edit.setText(path)

    def _on_confirm(self):
        if not self.selected_path or not self.path_edit.text().strip():
            return
        self.accept()

    def get_path(self):
        """返回选中的路径（用于保存绑定）"""
        return self.selected_path.strip()

    def get_display_name(self):
        """返回用于显示的短名称（文件名或文件夹名）"""
        if not self.selected_path:
            return ""
        return os.path.basename(self.selected_path.rstrip("/\\"))
