# -*- coding: utf-8 -*-
"""LT09-C · 同作废卷双签章员抢点印至多一笔（先挂红）。"""
from __future__ import annotations

import threading


def test_duo_signers_race_at_most_one(scrap_five):
    """双签章员并发抢点作废卷：主档零改，旁路只留一笔作废意图。"""
    from services import certs_svc

    barrier = threading.Barrier(2)
    results = []

    def stamp(signer: str):
        barrier.wait()
        try:
            certs_svc.create_item(
                {
                    "cert_no": f"CERT-RACE-{signer}",
                    "drum_no": "DRUM-SCRAP-05",
                    "grade": "9.5",
                    "status": "草稿",
                },
                signer,
            )
        except ValueError as e:
            results.append(("blocked", signer, str(e)))
        except Exception as e:  # noqa: BLE001 - 并发下任何异常都算失败
            results.append(("error", signer, repr(e)))

    t1 = threading.Thread(target=stamp, args=("signer-a",))
    t2 = threading.Thread(target=stamp, args=("signer-b",))
    t1.start(); t2.start(); t1.join(); t2.join()

    assert all(k == "blocked" for k, _, _ in results), results
    intents = [r for r in certs_svc.void_history() if r["drum_no"] == "DRUM-SCRAP-05"]
    assert len(intents) == 1, intents
    assert certs_svc.list_for_drum("DRUM-SCRAP-05") == []


def test_duo_signers_race_good_drum_single_claim(scrap_five):
    """非作废卷双签章员抢点印也只落一笔：同卷单签章锁定。"""
    from services import certs_svc

    barrier = threading.Barrier(2)
    outcomes = []

    def stamp(signer: str):
        barrier.wait()
        try:
            item = certs_svc.create_item(
                {
                    "cert_no": f"CERT-DUO-{signer}",
                    "drum_no": "DRUM-DUO-20",
                    "grade": "7.0",
                    "status": "草稿",
                },
                signer,
            )
            outcomes.append(("ok", signer, item["cert_no"]))
        except ValueError as e:
            outcomes.append(("blocked", signer, str(e)))

    t1 = threading.Thread(target=stamp, args=("signer-a",))
    t2 = threading.Thread(target=stamp, args=("signer-b",))
    t1.start(); t2.start(); t1.join(); t2.join()

    ok = [o for o in outcomes if o[0] == "ok"]
    assert len(ok) == 1, outcomes
    assert len(certs_svc.list_for_drum("DRUM-DUO-20")) == 1
