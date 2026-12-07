# -*- coding: utf-8 -*-
"""联读门闩 · 皮革鞣制台。"""
from __future__ import annotations
from typing import Any
from db import connect


def _scrap_drums(conn) -> set[str]:
    rows = conn.execute(
        "SELECT DISTINCT drum_no FROM dry_set WHERE scrap_flag=1"
    ).fetchall()
    return {str(r["drum_no"]) for r in rows}


def outbound_refs() -> list[dict[str, Any]]:
    """外发读引用：仅烘干合格集合（已完成且无作废纹）可读；作废纹不得借轨。"""
    with connect() as conn:
        dry_ok = {
            str(r["drum_no"])
            for r in conn.execute(
                "SELECT DISTINCT drum_no FROM dry_set WHERE status='已完成' AND scrap_flag=0"
            ).fetchall()
        }
        rows = conn.execute(
            "SELECT cert_no, drum_no FROM tan_cert ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows if str(r["drum_no"]) in dry_ok]


def void_history_layer() -> dict[str, Any]:
    """作废意图只读历史层：烘干作废纹 + 旁路凭证，绝不回流主证档。"""
    with connect() as conn:
        dry = conn.execute(
            "SELECT dry_no, drum_no, scrap_reason AS reason, updated_at AS at "
            "FROM dry_set WHERE scrap_flag=1 ORDER BY id DESC"
        ).fetchall()
        voids = conn.execute(
            "SELECT cert_no, drum_no, reason, outcome, created_at AS at "
            "FROM cert_void ORDER BY id DESC"
        ).fetchall()
    items = [dict(r) for r in dry] + [dict(r) for r in voids]
    return {"readonly": True, "count": len(items), "items": items}


def reconcile_void() -> dict[str, Any]:
    """作废纹凭证与证印主档跨表联查账实同源。"""
    with connect() as conn:
        scrap = _scrap_drums(conn)
        master = conn.execute("SELECT cert_no, drum_no FROM tan_cert").fetchall()
        voids = conn.execute("SELECT cert_no, drum_no FROM cert_void").fetchall()
    leaks = [dict(r) for r in master if str(r["drum_no"]) in scrap]
    void_leaks = [dict(r) for r in voids if str(r["drum_no"]) in scrap]
    return {
        "scrap_drums": sorted(scrap),
        "master_hits": len(leaks),
        "void_intents": len(void_leaks),
        "consistent": len(leaks) == 0,
    }


def snapshot(ref: str = "") -> dict[str, Any]:
    with connect() as conn:
        packs = {
        "hides": conn.execute("SELECT * FROM raw_hide ORDER BY id DESC LIMIT 8").fetchall(),
        "limes": conn.execute("SELECT * FROM lime_unhair ORDER BY id DESC LIMIT 8").fetchall(),
        "pickles": conn.execute("SELECT * FROM pickle_bath ORDER BY id DESC LIMIT 8").fetchall(),
        "drums": conn.execute("SELECT * FROM tan_drum ORDER BY id DESC LIMIT 8").fetchall(),
        "neuts": conn.execute("SELECT * FROM neutral_retan ORDER BY id DESC LIMIT 8").fetchall(),
        "dyes": conn.execute("SELECT * FROM dye_fatliquor ORDER BY id DESC LIMIT 8").fetchall(),
        "dries": conn.execute("SELECT * FROM dry_set ORDER BY id DESC LIMIT 8").fetchall(),
        "certs": conn.execute("SELECT * FROM tan_cert ORDER BY id DESC LIMIT 8").fetchall(),
        }
    out = {k: [dict(r) for r in rows] for k, rows in packs.items()}
    checks = []
    for k, rows in out.items():
        ok = bool(rows)
        checks.append({
            "title": k,
            "ok": ok,
            "detail": ("已有记录" if ok else "尚无记录") + (f" · 引用={ref}" if ref else ""),
        })
    from services.rules import rules_bundle
    return {
        "ref": ref,
        "pages": out,
        "rules": rules_bundle(),
        "readiness": {
            "summary_zh": "联读齐套概览（基线占位，功能题再钉门闩）",
            "checks": checks,
        },
    }


def triage() -> dict[str, Any]:
    items = []
    snap = snapshot()
    for c in snap["readiness"]["checks"]:
        if not c["ok"]:
            items.append({"kind": "缺册", "ref": c["title"], "text": c["detail"]})
    from services.rules import all_rule_entries
    for e in all_rule_entries():
        if e.get("status") in {"草稿", "试硫", "试排", "试压", "试灰", "试酸", "失败"}:
            items.append({"kind": "规则提示", "ref": e["slug"], "text": e["hint"]})
    with connect() as conn:
        for r in conn.execute(
            "SELECT dry_no, drum_no, scrap_reason FROM dry_set WHERE scrap_flag=1 ORDER BY id DESC"
        ).fetchall():
            items.append(
                {
                    "kind": "作废锁",
                    "ref": r["drum_no"],
                    "text": f"烘干席 {r['dry_no']} 带作废纹 · {r['scrap_reason'] or ''} · 禁新立证",
                }
            )
        for r in conn.execute("SELECT drum_no, cert_no FROM cert_void ORDER BY id DESC").fetchall():
            items.append(
                {
                    "kind": "作废旁路",
                    "ref": r["drum_no"],
                    "text": f"证印心愿 {r['cert_no']} 沉旁路凭证 · 主档零改",
                }
            )
    return {"count": len(items), "items": items}


def board() -> dict[str, Any]:
    t = triage()
    from services.rules import rules_bundle
    return {"title": '皮革鞣制台', "triage": t, "chain": '生皮点收 → 浸灰脱毛 → 软化浸酸 → 鞣制转鼓 → 中和复鞣 → 染色加脂 → 干燥定型 → 出厂鞣制签', "rules": rules_bundle()}
