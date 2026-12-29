"""Append-only log. Decisions are the user's; nothing here touches the portfolio or a broker."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from maratona.models import Proposal

OUTCOMES = ("approvata", "rifiutata", "rimandata")


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").split("\n") if x.strip()]


def _append(path: Path, event: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")


def propose(path: Path, proposal: Proposal, warnings: list[str], now: datetime) -> str:
    n = sum(e["evento"] == "proposta" for e in read(path)) + 1
    pid = f"P{n:04d}"
    _append(
        path,
        {
            "evento": "proposta",
            "id": pid,
            "quando": now.isoformat(timespec="seconds"),
            "avvisi": warnings,
            **proposal.model_dump(mode="json"),
        },
    )
    return pid


def decide(path: Path, pid: str, outcome: str, note: str, now: datetime) -> None:
    if outcome not in OUTCOMES:
        raise ValueError(f"Esito non valido: {outcome}")
    current = {p["id"]: p["stato"] for p in status(path)}
    if pid not in current:
        raise ValueError(f"Proposta inesistente: {pid}")
    if current[pid] in ("approvata", "rifiutata"):
        raise ValueError(f"{pid} già {current[pid]}: serve una nuova proposta")
    _append(
        path,
        {
            "evento": "decisione",
            "id": pid,
            "quando": now.isoformat(timespec="seconds"),
            "esito": outcome,
            "nota": "".join(c if c.isprintable() else " " for c in note),
        },
    )


def status(path: Path) -> list[dict]:
    """Every proposal with its latest decision."""
    out: dict[str, dict] = {}
    for e in read(path):
        if e["evento"] == "proposta":
            out[e["id"]] = {**e, "stato": "in attesa", "nota": ""}
        else:
            out[e["id"]] |= {"stato": e["esito"], "nota": e["nota"]}
    return list(out.values())
