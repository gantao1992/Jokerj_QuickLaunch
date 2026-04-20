# -*- coding: utf-8 -*-
"""配置管理：读写格子绑定信息到本地 JSON 文件"""

import json
import os
import sys

CONFIG_FILENAME = "grid_bindings.json"
DEFAULT_TOGGLE_HOTKEY = "Alt+2"


def _app_data_dir():
    """
    应用数据目录：源码运行与 exe 打包后都把配置放在可写、持久的位置。
    - 打包后：exe 所在目录（与 快捷启动.exe 同级），便于备份与拷贝
    - 源码运行：本模块所在项目目录
    """
    if getattr(sys, "frozen", False):
        # PyInstaller 等打包：sys.executable 为 exe 路径
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def get_config_path():
    """获取配置文件路径（与 exe 或项目目录同级）"""
    base = _app_data_dir()
    return os.path.join(base, CONFIG_FILENAME)


def _load_raw_config():
    """读取完整 JSON；文件不存在或损坏时返回带默认结构的 dict"""
    path = get_config_path()
    if not os.path.exists(path):
        return {"bindings": _default_bindings(), "toggle_hotkey": DEFAULT_TOGGLE_HOTKEY}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return {"bindings": _default_bindings(), "toggle_hotkey": DEFAULT_TOGGLE_HOTKEY}
        if "bindings" not in data:
            data["bindings"] = _default_bindings()
        if "toggle_hotkey" not in data or not str(data.get("toggle_hotkey", "")).strip():
            data["toggle_hotkey"] = DEFAULT_TOGGLE_HOTKEY
        return data
    except Exception:
        return {"bindings": _default_bindings(), "toggle_hotkey": DEFAULT_TOGGLE_HOTKEY}


def load_bindings():
    """
    加载绑定配置。
    返回: list of dict，每个 dict 含 key, path, name（共 9 个元素，key 为 0~8）
    """
    data = _load_raw_config()
    bindings = data.get("bindings", [])
    result = _default_bindings()
    for i, b in enumerate(bindings):
        if i < 9 and isinstance(b, dict):
            result[i]["path"] = b.get("path", "")
            result[i]["name"] = b.get("name", "")
    return result


def load_toggle_hotkey_string():
    """全局切换窗口快捷键，QKeySequence 便携字符串，默认 Alt+2"""
    return str(_load_raw_config().get("toggle_hotkey", DEFAULT_TOGGLE_HOTKEY)).strip() or DEFAULT_TOGGLE_HOTKEY


def _default_bindings():
    """默认 9 个空格子"""
    return [{"key": i, "path": "", "name": ""} for i in range(9)]


def save_bindings(bindings):
    """保存绑定配置。bindings 为 list of dict，含 key, path, name；保留已有 toggle_hotkey"""
    path = get_config_path()
    data = _load_raw_config()
    data["bindings"] = bindings
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def save_toggle_hotkey_string(hotkey_str):
    """仅更新全局热键字符串，保留 bindings"""
    path = get_config_path()
    data = _load_raw_config()
    data["toggle_hotkey"] = hotkey_str or DEFAULT_TOGGLE_HOTKEY
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
