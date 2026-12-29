"""Data contracts. Field names are Italian because the user edits these files by hand."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

ROOT = Path(__file__).resolve().parent.parent

AssetClass = Literal[
    "azione", "etf_azionario", "etf_obbligazionario", "obbligazione", "monetario", "materie_prime"
]

# FinanzaWorld's table has three buckets; commodities (ETC) sit with "azioni ed etf".
BUCKET = {
    "azione": "azioni_etf",
    "etf_azionario": "azioni_etf",
    "materie_prime": "azioni_etf",
    "etf_obbligazionario": "obbligazioni",
    "obbligazione": "obbligazioni",
    "monetario": "liquidita",
}


def _single_line(text: str) -> str:
    if not text.isprintable():
        raise ValueError("sono ammessi solo caratteri stampabili, su una riga")
    return text


# Shown to the user when deciding: must not be able to fake or hide terminal output.
Line = Annotated[str, Field(min_length=1, max_length=120), AfterValidator(_single_line)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Profile(Strict):
    eta: int = Field(ge=18, le=110)
    psicologia: Literal["ansiosa", "tranquilla", "aggressiva"]
    riserva_spese_eur: float = Field(ge=0)
    risparmio_annuo_eur: float = Field(default=0, ge=0)
    orizzonte_anni: int = Field(gt=0)
    punta_obbligazioni: float = Field(default=0, ge=0, le=65)
    desideri: list[str] = []
    vincoli: list[str] = []


class Position(Strict):
    id: str
    nome: str
    classe: AssetClass
    ticker: str | None = None
    isin: str | None = None
    quantita: float = Field(gt=0, description="Shares, or nominal value for bonds")
    prezzo_carico: float = Field(gt=0)
    valuta: str = "EUR"
    prezzo: float | None = Field(default=None, gt=0)
    prezzo_del: date | None = None
    acquistato_il: date | None = None
    cifra_destinata_eur: float | None = Field(default=None, gt=0)
    titolo_di_stato: bool = False
    cedola: float | None = Field(default=None, ge=0)
    scadenza: date | None = None
    rating: str | None = None

    @model_validator(mode="after")
    def _priceable(self) -> Position:
        if self.ticker is None and (self.prezzo is None or self.prezzo_del is None):
            raise ValueError(f"{self.id}: serve un ticker oppure prezzo + prezzo_del")
        return self


class Portfolio(Strict):
    aggiornato_il: date
    liquidita_eur: float = Field(ge=0)
    posizioni: list[Position] = []

    @model_validator(mode="after")
    def _unique_ids(self) -> Portfolio:
        ids = [p.id for p in self.posizioni]
        if len(ids) != len(set(ids)):
            raise ValueError("id duplicati nelle posizioni")
        return self


class Proposal(Strict):
    strumento: Line
    classe: AssetClass
    azione: Literal["compra", "accumula", "riduci", "vendi", "mantieni"]
    importo_eur: float = Field(ge=0)
    tesi: str = Field(min_length=10)
    contro: str = Field(min_length=10)
    invalidazione: str = Field(min_length=10)
    fiducia: Literal["bassa", "media", "alta"]
    orizzonte: Line
    fonti: list[str] = Field(min_length=1)
    cifra_destinata_eur: float | None = Field(default=None, gt=0)
    titolo_di_stato: bool = False
    rating: str | None = None
    strutturata: bool = False
    subordinata: bool = False


def read_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_config() -> dict:
    return read_yaml(ROOT / "config" / "metodo.yaml")
