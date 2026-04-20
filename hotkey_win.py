# -*- coding: utf-8 -*-
"""Windows RegisterHotKey：将 QKeySequence 转为 fsModifiers + vk，并注册/注销全局热键"""

import ctypes
from ctypes import wintypes

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QKeySequence

user32 = ctypes.windll.user32
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_uint, ctypes.c_uint]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL

HOTKEY_ID = 0x4D51

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000


def _qt_key_to_vk(qt_key):
    """将 Qt::Key（不含修饰键）转为 Windows 虚拟键码；不支持时返回 None"""
    if Qt.Key_0 <= qt_key <= Qt.Key_9:
        return ord("0") + (qt_key - Qt.Key_0)
    if Qt.Key_A <= qt_key <= Qt.Key_Z:
        return ord("A") + (qt_key - Qt.Key_A)
    if Qt.Key_F1 <= qt_key <= Qt.Key_F12:
        return 0x70 + (qt_key - Qt.Key_F1)  # VK_F1 .. VK_F12
    # 小键盘等可按需扩展
    return None


def qkeysequence_to_register_params(seq):
    """
    从 QKeySequence 得到 RegisterHotKey 的 (fsModifiers, vk)。
    必须包含至少一个修饰键且主键可映射；否则返回 None。
    """
    if seq.isEmpty() or seq.count() < 1:
        return None
    combo = int(seq[0])
    mods = combo & int(Qt.KeyboardModifierMask)
    qt_key = combo & ~int(Qt.KeyboardModifierMask)

    fs = MOD_NOREPEAT
    if mods & int(Qt.ShiftModifier):
        fs |= MOD_SHIFT
    if mods & int(Qt.ControlModifier):
        fs |= MOD_CONTROL
    if mods & int(Qt.AltModifier):
        fs |= MOD_ALT
    if mods & int(Qt.MetaModifier):
        fs |= MOD_WIN

    if fs == MOD_NOREPEAT:
        return None

    vk = _qt_key_to_vk(qt_key)
    if vk is None:
        return None
    return fs, vk


def register_global_hotkey(seq):
    """注册全局热键（hWnd=NULL，消息发到当前线程）。成功返回 True。"""
    params = qkeysequence_to_register_params(seq)
    if not params:
        return False
    fs, vk = params
    user32.UnregisterHotKey(None, HOTKEY_ID)
    return bool(user32.RegisterHotKey(None, HOTKEY_ID, fs, vk))


def unregister_global_hotkey():
    user32.UnregisterHotKey(None, HOTKEY_ID)


def default_toggle_sequence():
    return QKeySequence("Alt+2")


def sequence_from_config_string(s):
    if not s or not str(s).strip():
        return default_toggle_sequence()
    seq = QKeySequence(s)
    if seq.isEmpty():
        return default_toggle_sequence()
    return seq
