# CLAUDE.md

Comitato di agenti Claude per un portafoglio personale in stile FinanzaWorld. Propone, non esegue.

## Regole che non si toccano

- **Decide l'utente.** Non eseguire `maratona decidi` di tua iniziativa: solo dopo una sua decisione
  esplicita su quell'id. Non aggiungere integrazioni con broker o invio di ordini.
- **Dati personali solo in `portafoglio/`**, esclusa da git. Mai importi, quantità o nomi in ricerche
  web, commit, test o esempi. Il remote è su GitHub.
- **`docs/` è esclusa da git**: contiene libri coperti da copyright. In `conoscenza/` solo sintesi.
- **Nessun numero a memoria.** Prezzi, tassi e bilanci vengono dai comandi o da una fonte datata.
- **Un BLOCCO di `maratona proponi` non si aggira** ritoccando i dati della proposta.

## Architettura

- Il motore è Claude Code: `.claude/agents/` sono i ruoli, `.claude/skills/` i flussi. I subagenti non
  avviano altri subagenti: l'orchestrazione sta nella skill, nella sessione principale.
- `maratona/` è il livello deterministico. `method.py`, `bonds.py`, `valuation.py`, `blender.py` sono
  funzioni pure; la rete sta solo in `market.py`.
- `config/metodo.yaml` è l'unica fonte delle soglie. Ogni valore ha l'etichetta della fonte;
  `[NOSTRA]` indica ciò che non viene da FinanzaWorld. Mantienile quando modifichi.
- `portafoglio/registro.jsonl` si scrive solo in aggiunta: non riscrivere la storia.

## Cose non ovvie

- Niente stop loss: scelta dell'utente, coerente con il Metodo 2021. Le `soglia_riesame_*` chiedono
  solo di rileggere l'analisi. Non reintrodurre vendite automatiche dai documenti 2007-2011.
- Niente comparto a breve: spento dall'utente, per ora. Se torna, va riprogettato senza stop loss.
- Le quantità delle obbligazioni sono valori nominali e i prezzi sono su base 100.
- Londra quota in pence (`GBp`): la conversione è in `market.eur_per_unit`.

## Convenzioni

Italiano per testi utente, YAML, prompt, comandi CLI e commit. Inglese per codice e docstring; i campi
dei modelli Pydantic sono in italiano perché l'utente modifica quei file.

## Comandi

```bash
uv sync
uv run pytest -q
uv run ruff check . && uv run ruff format --check .
uv run maratona --help
uv run maratona --cartella ALTRA_CARTELLA quadro   # per provare senza i dati veri
```
