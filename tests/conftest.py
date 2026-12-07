# -*- coding: utf-8 -*-
"""LT09 共用夹具 · 作废五号偷印夹具（先挂红，后救绿）。"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

_RELOAD_PREFIX = ("services", "db", "auth", "seed", "session_util", "http_core", "main")


@pytest.fixture
def lab(tmp_path, monkeypatch):
    """每测一库；重载模块使 LEATHERTAN_DATA 生效。"""
    monkeypatch.setenv("LEATHERTAN_DATA", str(tmp_path))
    monkeypatch.setenv("LAB_FRONTEND", str(ROOT / "frontend"))
    for name in list(sys.modules):
        if name in _RELOAD_PREFIX or name.startswith("services."):
            del sys.modules[name]
    from db import ensure_db

    ensure_db()
    return tmp_path


@pytest.fixture
def scrap_five(lab):
    """作废五号偷印夹具：含水探针已打脆裂作废纹的五号烘干席。"""
    from services import dries_svc

    row = dries_svc.create_item(
        {
            "dry_no": "DRY-SCRAP-05",
            "drum_no": "DRUM-SCRAP-05",
            "moisture_pct": "21.5",
            "status": "已完成",
            "note": "含水探针 21.5% · 五号",
        },
        "probe",
    )
    marked = dries_svc.mark_scrap("DRY-SCRAP-05", "含水探针脆裂作废纹", "probe")
    assert marked["scrap_flag"] == 1
    return marked
