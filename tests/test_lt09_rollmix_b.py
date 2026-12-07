# -*- coding: utf-8 -*-
"""LT09-B · 配色拼卷候区：作废卷不得假绿（先挂红）。"""
from __future__ import annotations


def _dye(drum_no: str, dye_no: str, status: str = "待染"):
    from services import dyes_svc

    return dyes_svc.create_item(
        {
            "dye_no": dye_no,
            "drum_no": drum_no,
            "fat_pct": "3.2",
            "status": status,
            "note": "拼卷候选",
        },
        "colorist",
    )


def test_scrap_roll_lamp_not_green(scrap_five):
    """含作废纹卷的拼卷候区显作废锁红，绝不外发绿。"""
    from services import dyes_svc, tan_gate

    _dye("DRUM-SCRAP-05", "DYE-SCRAP-A")
    _dye("DRUM-SCRAP-05", "DYE-SCRAP-B")

    bundles = dyes_svc.roll_mix_bundles()
    hit = [b for b in bundles["groups"] if b["drum_no"] == "DRUM-SCRAP-05"]
    assert hit, "拼卷候区应含该卷"
    g = hit[0]
    assert g["state"] == "作废锁"
    assert g["outbound_ok"] is False
    assert g["green"] is False

    # 禁止作废纹皮借可外发读轨
    refs = tan_gate.outbound_refs()
    assert "DRUM-SCRAP-05" not in [r["drum_no"] for r in refs]

    # 作废意图只沉只读历史层
    hist = tan_gate.void_history_layer()
    assert any(r["drum_no"] == "DRUM-SCRAP-05" for r in hist["items"])
    assert hist["readonly"] is True


def test_good_roll_lamp_green(scrap_five):
    """同场合格卷（烘干已完成且无作废纹）仍可外发绿，锁不误伤。"""
    from services import certs_svc, dries_svc, dyes_svc, tan_gate

    dries_svc.create_item(
        {
            "dry_no": "DRY-GOOD-11",
            "drum_no": "DRUM-GOOD-11",
            "moisture_pct": "8.0",
            "status": "已完成",
            "note": "烘干合格",
        },
        "dryer",
    )
    good = certs_svc.create_item(
        {
            "cert_no": "CERT-GOOD-11",
            "drum_no": "DRUM-GOOD-11",
            "grade": "8.5",
            "status": "草稿",
        },
        "signer-a",
    )
    _dye("DRUM-GOOD-11", "DYE-GOOD-A")

    bundles = dyes_svc.roll_mix_bundles()
    g = [b for b in bundles["groups"] if b["drum_no"] == "DRUM-GOOD-11"][0]
    assert g["state"] == "可外发"
    assert g["green"] is True
    assert g["outbound_ok"] is True

    refs = tan_gate.outbound_refs()
    assert "DRUM-GOOD-11" in [r["drum_no"] for r in refs]
    assert good["cert_no"] in [r["cert_no"] for r in refs]
