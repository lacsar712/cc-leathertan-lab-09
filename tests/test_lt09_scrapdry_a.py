# -*- coding: utf-8 -*-
"""LT09-A · 烘干作废纹席：证码已立/烘干仍示作废纹（先挂红）。"""
from __future__ import annotations

import pytest


def test_scrap_five_cannot_raise_cert_master(scrap_five):
    """作废纹档禁止新立出厂证：主表零增、外发号不涨、旁路留痕。"""
    from services import certs_svc, dries_svc, tan_gate

    before_master = len(certs_svc.list_items())
    before_outbound = len(tan_gate.outbound_refs())

    with pytest.raises(ValueError) as ei:
        certs_svc.create_item(
            {
                "cert_no": "CERT-SCRAP-05",
                "drum_no": "DRUM-SCRAP-05",
                "grade": "9.0",
                "status": "草稿",
            },
            "signer-a",
        )
    assert "作废" in str(ei.value)

    # 证码主表不抬头
    assert len(certs_svc.list_items()) == before_master
    assert not any(r["cert_no"] == "CERT-SCRAP-05" for r in certs_svc.list_items())
    assert certs_svc.list_for_drum("DRUM-SCRAP-05") == []

    # 外发号不涨
    assert len(tan_gate.outbound_refs()) == before_outbound
    assert "DRUM-SCRAP-05" not in [r["drum_no"] for r in tan_gate.outbound_refs()]

    # 作废意图沉旁路凭证只读历史层
    history = certs_svc.void_history()
    assert any(
        r["cert_no"] == "CERT-SCRAP-05" and "作废" in (str(r["outcome"]) + str(r["reason"]))
        for r in history
    )

    # 作废由头写烘干工位详情
    row = dries_svc.get_by_number("DRY-SCRAP-05")
    assert row["scrap_flag"] == 1
    assert "脆裂" in str(row["note"])

    # 烘干工位不可打印
    with pytest.raises(ValueError) as pe:
        dries_svc.print_ticket(row["id"])
    assert "作废" in str(pe.value)

    # 含水探针栏同显作废锁
    locks = dries_svc.scrap_locks()
    assert any(
        x["dry_no"] == "DRY-SCRAP-05" and str(x["label"]).startswith("作废锁")
        for x in locks["items"]
    )

    # 作废纹凭证与证印主档跨表联查账实同源
    report = tan_gate.reconcile_void()
    assert report["consistent"] is True
    assert report["master_hits"] == 0


def test_scrap_mark_cannot_be_renovated(scrap_five):
    """作废纹不翻新：不得改回合格/已完成档，也不得注销作废锁。"""
    from services import dries_svc

    with pytest.raises(ValueError) as ei:
        dries_svc.update_status(scrap_five["id"], "已完成", "chief")
    assert "作废" in str(ei.value)

    row = dries_svc.get_by_number("DRY-SCRAP-05")
    assert row["scrap_flag"] == 1
    assert row["status"] == "已完成"
