"""Allocation targets, position signals and proposal checks. Pure functions, no network."""

from __future__ import annotations

from dataclasses import dataclass

from maratona.models import BUCKET, Position, Profile, Proposal

PRUDENCE = ["ansiosa", "tranquilla", "aggressiva"]
RATINGS = [
    "AAA", "AA+", "AA", "AA-", "A+", "A", "A-", "BBB+", "BBB", "BBB-",
    "BB+", "BB", "BB-", "B+", "B", "B-", "CCC+", "CCC", "CCC-", "CC", "C", "D",
]  # fmt: skip


def band(profile: Profile) -> str:
    """Age and temperament may disagree: the more prudent one wins."""
    by_age = "ansiosa" if profile.eta >= 70 else "tranquilla" if profile.eta >= 50 else "aggressiva"
    return min(by_age, profile.psicologia, key=PRUDENCE.index)


def target_allocation(profile: Profile, cfg: dict) -> dict[str, float]:
    base = dict(cfg["allocazione"][band(profile)])
    if profile.punta_obbligazioni > base["azioni_etf"]:
        raise ValueError("La punta obbligazioni supera la quota azioni del profilo")
    base["obbligazioni"] += profile.punta_obbligazioni
    base["azioni_etf"] -= profile.punta_obbligazioni
    return base


def bucket_of(position: Position | Proposal) -> str:
    return BUCKET[position.classe]


@dataclass(frozen=True)
class Signal:
    livello: str  # riesame | nota
    testo: str


def position_signals(
    p: Position, price: float, peak: float | None, invested_eur: float, weight_pct: float, cfg: dict
) -> list[Signal]:
    """What the Method says about one holding. `peak` is the highest close since purchase."""
    m, out = cfg["metodo"], []
    gain = (price / p.prezzo_carico - 1) * 100

    if BUCKET[p.classe] != "azioni_etf":
        return out

    limit = m["soglia_riesame_azioni"] if p.classe == "azione" else m["soglia_riesame_etf"]
    if gain <= limit:
        out.append(Signal("riesame", f"{gain:+.1f}% (soglia {limit}%): rifare 4 Filtri e valore"))
    peak_gain = (max(peak, price) / p.prezzo_carico - 1) * 100 if peak else gain
    if peak_gain >= m["top_vincitore"]:
        out.append(Signal("nota", f"TopVincitore: {gain:+.1f}%, massimo {peak_gain:+.1f}%"))
        given_back = (peak_gain - gain) / peak_gain * 100
        if given_back >= m["restituzione_profitti"]:
            out.append(
                Signal(
                    "riesame",
                    f"Restituito il {given_back:.0f}% del profitto massimo: "
                    "bussola take profit, verificare le 3 ragioni per vendere",
                )
            )
    if p.classe == "azione" and weight_pct > m["peso_max_singola_azione"]:
        out.append(Signal("riesame", f"Pesa il {weight_pct:.1f}%: concentrazione alta"))
    if p.cifra_destinata_eur and invested_eur < p.cifra_destinata_eur * 0.98:
        done = invested_eur / p.cifra_destinata_eur * 100
        out.append(Signal("nota", f"Posizione completata al {done:.0f}% della cifra destinata"))
    return out


def below_minimum_rating(rating: str, minimum: str) -> bool:
    if rating.upper() not in RATINGS:
        raise ValueError(f"Rating non riconosciuto: {rating} (usare la scala S&P)")
    return RATINGS.index(rating.upper()) > RATINGS.index(minimum)


def check_proposal(
    p: Proposal, buckets_eur: dict[str, float], profile: Profile, cfg: dict
) -> tuple[list[str], list[str]]:
    """Return (blocking violations, warnings). Exits are never blocked."""
    blocks: list[str] = []
    warns: list[str] = []
    if p.azione not in ("compra", "accumula"):
        return blocks, warns
    if p.importo_eur <= 0:
        return ["Un acquisto richiede importo_eur positivo"], warns

    total = sum(buckets_eur.values())
    available = buckets_eur["liquidita"]
    bucket = bucket_of(p)
    if total <= 0:
        return ["Patrimonio investibile nullo: la riserva spese assorbe tutto"], warns
    if bucket != "liquidita":
        if p.importo_eur > available:
            blocks.append(f"Servono {p.importo_eur:,.0f} €, investibili {available:,.0f} €")
        target = target_allocation(profile, cfg)[bucket]
        after = (buckets_eur[bucket] + p.importo_eur) / total * 100
        if after > target + cfg["allocazione"]["tolleranza_punti"]:
            warns.append(f"{bucket} salirebbe al {after:.1f}% contro un target del {target:g}%")

    if p.classe == "obbligazione":
        b = cfg["obbligazioni"]
        if p.strutturata:
            blocks.append("Obbligazione strutturata: vietata dal Metodo")
        if p.subordinata:
            warns.append("Subordinata: in caso di insolvenza si è pagati dopo gli altri creditori")
        if p.rating is None:
            blocks.append("Rating mancante")
        elif below_minimum_rating(p.rating, b["rating_minimo"]):
            blocks.append(f"Rating {p.rating} sotto {b['rating_minimo']}: è speculazione")
        if (
            not p.titolo_di_stato
            and p.importo_eur / total * 100 > b["peso_max_emittente_corporate"]
        ):
            warns.append("Emittente corporate oltre il peso massimo")

    if p.classe == "azione" and p.azione == "compra":
        if p.cifra_destinata_eur is None:
            blocks.append("Prima tranche: indicare cifra_destinata_eur")
        else:
            share = p.importo_eur / p.cifra_destinata_eur * 100
            if share > cfg["metodo"]["prima_tranche_max"]:
                blocks.append(f"Prima tranche al {share:.0f}%: la gradualità chiede 20-40%")
            if p.cifra_destinata_eur / total * 100 > cfg["metodo"]["peso_max_singola_azione"]:
                warns.append("La cifra destinata supera il peso massimo per singola azione")
    return blocks, warns
