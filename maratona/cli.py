"""Command line used by the agents, and by the user."""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path

from pydantic import ValidationError

from maratona import journal, market, snapshot
from maratona.blender import blend
from maratona.bonds import analyse_bond
from maratona.method import band, check_proposal, target_allocation
from maratona.models import ROOT, Portfolio, Profile, Proposal, load_config, read_yaml
from maratona.valuation import scenarios


def _load(folder: Path) -> tuple[Portfolio, Profile]:
    for name in ("portafoglio.yaml", "profilo.yaml"):
        if not (folder / name).exists():
            raise FileNotFoundError(f"Manca {folder / name}: in Claude usa /profilo")
    return (
        Portfolio.model_validate(read_yaml(folder / "portafoglio.yaml")),
        Profile.model_validate(read_yaml(folder / "profilo.yaml")),
    )


def _snapshot(args) -> tuple[snapshot.Snapshot, Profile, dict]:
    cfg = load_config()
    portfolio, profile = _load(args.cartella)
    return snapshot.build(portfolio, profile, cfg, date.today()), profile, cfg


def cmd_quadro(args) -> None:
    snap, profile, cfg = _snapshot(args)
    target = target_allocation(profile, cfg)
    total = snap.investable_eur
    print(f"QUADRO al {date.today()}  |  fascia: {band(profile)}")
    print(f"Patrimonio investibile: {total:,.0f} €  (riserva spese esclusa)")
    print(f"\n{'Comparto':<14}{'Valore €':>12}{'Peso':>8}{'Target':>8}{'Scarto':>8}")
    for name, value in snap.buckets_eur.items():
        weight = value / total * 100 if total else 0.0
        gap = weight - target[name]
        flag = "  <-- fuori tolleranza" if abs(gap) > cfg["allocazione"]["tolleranza_punti"] else ""
        print(f"{name:<14}{value:>12,.0f}{weight:>7.1f}%{target[name]:>7.1f}%{gap:>+8.1f}{flag}")
    print("\nPosizioni")
    for r in sorted(snap.rows, key=lambda r: -r.value_eur):
        p = r.position
        print(f"- {p.id}: {p.nome} | {r.price:,.2f} | {r.value_eur:,.0f} € | {r.gain_pct:+.1f}%")
        for s in r.signals:
            print(f"    [{s.livello}] {s.testo}")
    stocks = sum(r.position.classe == "azione" for r in snap.rows)
    m = cfg["metodo"]
    print(f"\nAzioni singole: {stocks} (il Metodo suggerisce {m['azioni_min']}-{m['azioni_max']})")
    for problem in snap.problems:
        print(f"ATTENZIONE: {problem}")


def cmd_frulla(args) -> None:
    info, lines = market.fundamentals(args.ticker)
    checks, warnings = blend(info, lines, date.today())
    print(f"FRULLATORE {args.ticker}: {info.get('longName')} | {info.get('sector')}")
    print(f"Prezzo {info.get('currentPrice')} {info.get('currency')} | dati Yahoo {date.today()}\n")
    for c in checks:
        print(f"[{c.esito:^4}] {c.voce:<28}{c.valore:>16}   soglia {c.soglia}")
    counts = {k: sum(c.esito == k for c in checks) for k in ("ok", "no", "n.d.")}
    print(f"\nSuperati {counts['ok']}, non superati {counts['no']}, senza dato {counts['n.d.']}")
    print("Da valutare a mano: business, manager, barriere, nicchia, ciclicità, catalizzatore.")
    for w in warnings:
        print(f"ATTENZIONE: {w}")


def cmd_valore(args) -> None:
    cfg = load_config()["valutazione"]
    if args.tasso is None:
        rf, when = market.ecb_latest(market.RATES["Curva AAA area euro 10 anni"])
        source = f"curva AAA area euro, {when}"
    else:
        rf, source = args.tasso, "indicato a mano"
    print(f"Titolo di Stato decennale {rf:.2f}% ({source}) + premio {cfg['premio_rischio']}%")
    if args.crescita > cfg["crescita_max"]:
        print(f"ATTENZIONE: crescita ridotta al tetto del {cfg['crescita_max']}%")
    for name, value in scenarios(args.eps, args.crescita, rf, cfg).items():
        margin = (1 - args.prezzo / value) * 100
        print(f"{name:<12} valore {value:>10,.2f}   margine di sicurezza {margin:>+7.1f}%")
    print(
        f"Riferimento Graham: margine del {cfg['margine_sicurezza']}%. EPS e tasso: stessa valuta."
    )


def cmd_bond(args) -> None:
    fisco = load_config()["fisco_italia"]
    tax = fisco["aliquota_titoli_stato"] if args.stato else fisco["aliquota_ordinaria"]
    r = analyse_bond(
        args.prezzo, args.cedola, args.scadenza, args.regolamento or date.today(), tax,
        args.frequenza, fisco["bollo_annuo"],
    )  # fmt: skip
    up = (r.price_if_rates_up_1pt / args.prezzo - 1) * 100
    down = (r.price_if_rates_down_1pt / args.prezzo - 1) * 100
    print(f"Rateo {r.accrued:.3f} | prezzo tel quel {r.dirty_price:.3f}")
    print(f"Rendimento lordo a scadenza {r.gross_yield:.2f}%")
    print(f"Rendimento netto {r.net_yield:.2f}% (imposta {tax}%, bollo {fisco['bollo_annuo']}%)")
    print(f"Duration {r.macaulay:.2f} anni | modificata {r.modified_duration:.2f}")
    print(f"Tassi +1 punto: prezzo {r.price_if_rates_up_1pt:.2f} ({up:+.1f}%)")
    print(f"Tassi -1 punto: prezzo {r.price_if_rates_down_1pt:.2f} ({down:+.1f}%)")


def cmd_tassi(_args) -> None:
    def line(item: tuple[str, str]) -> str:
        name, series = item
        try:
            value, when = market.ecb_latest(series)
            return f"{name:<50}{value:>6.2f}%   ({when})"
        except market.MarketDataError as exc:
            return f"{name:<50}  n.d.   ({exc})"

    with ThreadPoolExecutor(max_workers=4) as pool:
        print("\n".join(pool.map(line, market.RATES.items())))


def cmd_proponi(args) -> None:
    proposal = Proposal.model_validate(read_yaml(args.file))
    snap, profile, cfg = _snapshot(args)
    blocks, warnings = check_proposal(proposal, snap.buckets_eur, profile, cfg)
    if not snap.complete and proposal.azione in ("compra", "accumula"):
        blocks.append("Portafoglio valutato solo in parte: sistemare i prezzi mancanti")
    for w in warnings:
        print(f"AVVISO: {w}")
    if blocks:
        for b in blocks:
            print(f"BLOCCO: {b}")
        raise ValueError("Proposta NON registrata")
    pid = journal.propose(args.cartella / "registro.jsonl", proposal, warnings, datetime.now())
    print(f"{pid} registrata, in attesa della decisione dell'utente.")


def cmd_decidi(args) -> None:
    path = args.cartella / "registro.jsonl"
    journal.decide(path, args.id, args.esito, args.nota, datetime.now())
    print(f"{args.id}: {args.esito}. Nessun ordine è stato inviato.")


def cmd_registro(args) -> None:
    items = journal.status(args.cartella / "registro.jsonl")
    if args.in_attesa:
        items = [i for i in items if i["stato"] in ("in attesa", "rimandata")]
    if not items:
        print("Nessuna proposta.")
    for i in items:
        print(
            f"{i['id']} {i['quando'][:10]} [{i['stato']}] {i['azione']} {i['strumento']} "
            f"{i['importo_eur']:,.0f} € (fiducia {i['fiducia']})"
        )
        if i["subordinata"]:
            print("    ATTENZIONE: obbligazione subordinata")
        for w in i["avvisi"]:
            print(f"    AVVISO: {w}")
        if i["nota"]:
            print(f"    nota: {i['nota']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="maratona", description=__doc__, allow_abbrev=False)
    parser.add_argument("--cartella", type=Path, default=ROOT / "portafoglio")
    sub = parser.add_subparsers(required=True)

    def add(name: str, func, text: str) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=text)
        p.set_defaults(func=func)
        return p

    add("quadro", cmd_quadro, "portafoglio, scostamenti dal target e segnali del Metodo")
    add("tassi", cmd_tassi, "tassi BCE, curva euro, BTP decennale, inflazione")
    p = add("frulla", cmd_frulla, "Frullatore su un'azione")
    p.add_argument("ticker")
    p = add("valore", cmd_valore, "valore intrinseco per azione")
    p.add_argument("--eps", type=float, required=True)
    p.add_argument("--crescita", type=float, required=True, help="%% annua per 10 anni")
    p.add_argument("--prezzo", type=float, required=True)
    p.add_argument("--tasso", type=float, help="%% del decennale; default curva euro BCE")
    p = add("bond", cmd_bond, "rendimento, duration e sensibilità ai tassi")
    p.add_argument("--prezzo", type=float, required=True, help="corso secco")
    p.add_argument("--cedola", type=float, required=True, help="%% annua, 0 per BOT e zero coupon")
    p.add_argument("--scadenza", type=date.fromisoformat, required=True)
    p.add_argument("--regolamento", type=date.fromisoformat)
    p.add_argument("--frequenza", type=int, default=2)
    p.add_argument("--stato", action="store_true", help="titolo di Stato: aliquota ridotta")
    p = add("proponi", cmd_proponi, "controlla e registra una proposta")
    p.add_argument("file", type=Path)
    p = add("decidi", cmd_decidi, "registra la decisione dell'utente")
    p.add_argument("id")
    p.add_argument("esito", choices=journal.OUTCOMES)
    p.add_argument("--nota", default="")
    p = add("registro", cmd_registro, "elenco delle proposte")
    p.add_argument("--in-attesa", action="store_true")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    try:
        args.func(args)
    except (ValidationError, ValueError, FileNotFoundError, market.MarketDataError) as exc:
        sys.exit(f"ERRORE: {exc}")


if __name__ == "__main__":
    main()
