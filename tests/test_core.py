from argparse import Namespace
from datetime import date, datetime

import pytest
import yaml

from maratona import cli, journal, market, snapshot
from maratona.blender import blend, dividend_streak
from maratona.bonds import analyse_bond
from maratona.method import (
    band,
    check_proposal,
    position_signals,
    target_allocation,
)
from maratona.models import ROOT, Portfolio, Position, Profile, Proposal, load_config, read_yaml
from maratona.valuation import intrinsic_value, scenarios

CFG = load_config()
EXAMPLES = ROOT / "config" / "esempi"


def profile(**kw):
    base = dict(eta=40, psicologia="aggressiva", riserva_spese_eur=0, orizzonte_anni=20)
    return Profile(**base | kw)


def stock(**kw):
    base = dict(id="x", nome="X", classe="azione", ticker="X", quantita=10, prezzo_carico=100)
    return Position(**base | kw)


def proposal(**kw):
    base = dict(
        strumento="X", classe="azione", azione="compra", importo_eur=1000,
        cifra_destinata_eur=4000, tesi="tesi abbastanza lunga", contro="contro abbastanza lungo",
        invalidazione="quando cambia tutto", fiducia="media", orizzonte="10 anni", fonti=["f"],
    )  # fmt: skip
    return Proposal(**base | kw)


BUCKETS = {"liquidita": 50_000.0, "obbligazioni": 20_000.0, "azioni_etf": 30_000.0}


# --- bonds ---------------------------------------------------------------
def test_par_bond_yields_its_coupon():
    r = analyse_bond(100, 4, date(2036, 1, 1), date(2026, 1, 1), 0, freq=1)
    assert r.gross_yield == pytest.approx(4, abs=0.02)
    assert r.accrued == 0


def test_zero_coupon_duration_is_maturity():
    r = analyse_bond(97, 0, date(2027, 1, 1), date(2026, 1, 1), 12.5)
    assert r.macaulay == pytest.approx(1)
    assert r.gross_yield == pytest.approx(100 / 97 * 100 - 100)
    assert r.net_yield == pytest.approx((100 - 0.125 * 3) / 97 * 100 - 100)


def test_accrued_and_rate_sensitivity():
    r = analyse_bond(100, 4, date(2034, 3, 1), date(2026, 6, 1), 12.5)
    assert r.accrued == pytest.approx(2 * 92 / 184)
    assert r.price_if_rates_up_1pt < 100 < r.price_if_rates_down_1pt
    assert r.net_yield < r.gross_yield


def test_expired_bond_rejected():
    with pytest.raises(ValueError):
        analyse_bond(100, 4, date(2025, 1, 1), date(2026, 1, 1), 12.5)


# --- allocation ----------------------------------------------------------
def test_more_prudent_band_wins():
    assert band(profile(eta=72)) == "ansiosa"
    assert band(profile(psicologia="ansiosa")) == "ansiosa"
    assert band(profile(eta=55)) == "tranquilla"


def test_target_tilts_towards_bonds():
    t = target_allocation(profile(punta_obbligazioni=10), CFG)
    assert t == {"liquidita": 5, "obbligazioni": 40, "azioni_etf": 55}
    assert sum(t.values()) == 100


# --- method --------------------------------------------------------------
def test_a_loss_only_ever_asks_for_a_review():
    for price in (92, 50, 5):
        assert [s.livello for s in position_signals(stock(), price, None, 1000, 5, CFG)] == [
            "riesame"
        ]
    assert position_signals(stock(classe="etf_azionario"), 92, None, 1000, 5, CFG) == []


def test_take_profit_compass():
    texts = [s.testo for s in position_signals(stock(), 130, 160, 1000, 5, CFG)]
    assert any("50%" in t for t in texts)
    assert len(position_signals(stock(), 155, 160, 1000, 5, CFG)) == 1


# --- proposals -----------------------------------------------------------
def test_valid_first_tranche_passes():
    assert check_proposal(proposal(), BUCKETS, profile(), CFG) == ([], [])


@pytest.mark.parametrize(
    "kw",
    [
        {"importo_eur": 3000},
        {"cifra_destinata_eur": None},
        {"importo_eur": 60_000, "cifra_destinata_eur": 200_000},
        {"classe": "obbligazione", "rating": "BB+"},
        {"classe": "obbligazione"},
        {"classe": "obbligazione", "rating": "AAA", "strutturata": True},
    ],
)
def test_blocked_proposals(kw):
    assert check_proposal(proposal(**kw), BUCKETS, profile(), CFG)[0]


def test_sales_are_never_blocked():
    assert check_proposal(proposal(azione="vendi"), BUCKETS, profile(), CFG) == ([], [])


# --- valuation and blender -----------------------------------------------
def test_intrinsic_value_matches_perpetuity():
    assert intrinsic_value(10, 2, 7, 2) == pytest.approx(10 * 1.02 / 0.05)


def test_scenarios_are_ordered_and_losses_rejected():
    s = scenarios(5, 8, 3, CFG["valutazione"])
    assert s["pessimista"] < s["prudente"] < s["base"]
    with pytest.raises(ValueError):
        scenarios(-1, 8, 3, CFG["valutazione"])


def test_blender_never_invents_data():
    checks, warnings = blend({"currency": "EUR", "financialCurrency": "USD"}, {}, date(2026, 6, 1))
    by_name = {c.voce: c.esito for c in checks}
    assert by_name["EV/FCF"] == by_name["ROE"] == "n.d."
    assert any("bilancio in USD" in w for w in warnings)


def test_dividend_streak_ignores_current_year():
    assert dividend_streak({2025: 1, 2024: 1, 2022: 1}, date(2026, 6, 1)) == 2


# --- snapshot and journal ------------------------------------------------
def test_snapshot_values_reserve_fx_and_missing_prices(monkeypatch):
    quotes = {"A.L": (500.0, "GBp"), "EURGBP=X": (0.8, "GBP")}

    def fake_quote(ticker):
        if ticker not in quotes:
            raise market.MarketDataError("giù")
        return quotes[ticker]

    monkeypatch.setattr(market, "quote", fake_quote)
    pf = Portfolio(
        aggiornato_il=date(2026, 1, 1),
        liquidita_eur=30_000,
        posizioni=[
            stock(id="a", ticker="A.L", prezzo_carico=400),
            stock(id="rotto", ticker="BOH"),
            Position(
                id="b", nome="B", classe="obbligazione", quantita=10_000, prezzo_carico=99,
                prezzo=98, prezzo_del=date(2026, 1, 1),
            ),
        ],
    )  # fmt: skip
    s = snapshot.build(pf, profile(riserva_spese_eur=20_000), CFG, date(2026, 1, 2))
    assert s.buckets_eur["azioni_etf"] == pytest.approx(10 * 5 / 0.8)
    assert s.buckets_eur["obbligazioni"] == pytest.approx(9_800)
    assert s.buckets_eur["liquidita"] == 10_000
    assert not s.complete


def test_journal_keeps_history_and_final_decisions(tmp_path):
    path, now = tmp_path / "r.jsonl", datetime(2026, 1, 1)
    pid = journal.propose(path, proposal(), [], now)
    journal.decide(path, pid, "rimandata", "ci penso", now)
    journal.decide(path, pid, "approvata", "", now)
    assert journal.status(path)[0]["stato"] == "approvata"
    assert len(journal.read(path)) == 3
    with pytest.raises(ValueError):
        journal.decide(path, pid, "rifiutata", "", now)
    with pytest.raises(ValueError):
        journal.decide(path, "P9999", "approvata", "", now)


def test_example_files_are_valid():
    Profile.model_validate(read_yaml(EXAMPLES / "profilo.yaml"))
    Portfolio.model_validate(read_yaml(EXAMPLES / "portafoglio.yaml"))
    Proposal.model_validate(read_yaml(EXAMPLES / "proposta.yaml"))


@pytest.mark.parametrize(
    "path",
    [
        *(ROOT / ".claude" / "agents").glob("*.md"),
        *(ROOT / ".claude" / "skills").glob("*/SKILL.md"),
    ],
    ids=lambda p: p.stem if p.stem != "SKILL" else p.parent.name,
)
def test_agent_and_skill_headers_load(path):
    header = yaml.safe_load(path.read_text(encoding="utf-8").split("---")[1])
    assert header["name"] == (path.stem if path.stem != "SKILL" else path.parent.name)
    assert header["description"]


def test_only_the_user_can_start_decidi():
    text = (ROOT / ".claude" / "skills" / "decidi" / "SKILL.md").read_text(encoding="utf-8")
    assert yaml.safe_load(text.split("---")[1])["disable-model-invocation"] is True


def test_journal_survives_unusual_line_separators(tmp_path):
    path, now = tmp_path / "r.jsonl", datetime(2026, 1, 1)
    pid = journal.propose(path, proposal(tesi="riga uno\u2028riga due\x85fine"), [], now)
    journal.decide(path, pid, "rimandata", "nota\u2028con\x1b[2K trucco", now)
    assert len(journal.read(path)) == 2
    assert journal.status(path)[0]["nota"].isprintable()


@pytest.mark.parametrize("name", ["X\nP0002 [approvata]", "X\x1b[2K", "X\u202eY", "", "X" * 200])
def test_instrument_name_cannot_spoof_the_output(name):
    with pytest.raises(ValueError):
        proposal(strumento=name)


def test_registro_shows_warnings_before_the_decision(tmp_path, capsys):
    bond = proposal(classe="obbligazione", rating="BBB", subordinata=True)
    journal.propose(tmp_path / "registro.jsonl", bond, ["oltre il target"], datetime(2026, 1, 1))
    cli.cmd_registro(Namespace(cartella=tmp_path, in_attesa=True))
    out = capsys.readouterr().out
    assert "subordinata" in out and "oltre il target" in out
