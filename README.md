# Pantheon — Trading Agents Arena

> Dieci divinità del pantheon greco, dieci agenti di trading autonomi, dieci stili cognitivi diversi. Un'arena dove la differenza non è chi guadagna di più, ma **come** ogni agente vede e interpreta lo stesso mercato.

---

## Cosa è Pantheon

Pantheon è un sistema di **simulazione competitiva tra agenti di trading basati su LLM**. Ogni agente:

- è ispirato a una divinità del pantheon greco e ne adotta la **personalità** (Zeus solenne e macro, Hermes telegrafico e intraday, Athena calma e analitica, Ares aggressivo, ...);
- è alimentato da un **modello LLM diverso** — Anthropic, Google, OpenAI o un modello locale tramite Ollama;
- applica una **strategia tecnica diversa** (trend-following, momentum, mean reversion, breakout, contrarian, volatilità, sentiment, factor rotation, ...);
- opera su un **mercato diverso** (indici, FX, crypto, commodities, ETF, small-cap, ...);
- ha accesso a un **toolkit di funzioni analitiche dedicato**, dal quale il modello sceglie autonomamente quali invocare per leggere lo stato del mercato.

Ogni divinità parte con lo stesso capitale, prende decisioni `BUY` / `SELL` / `HOLD` ad ogni tick di simulazione, e accompagna ciascuna decisione con una motivazione testuale coerente con la propria persona. Tutto viene registrato e visualizzato su una dashboard.

## Cosa Pantheon **non** è

- **Non è un sistema di trading reale.** È una simulazione su dati storici (e inizialmente sintetici): niente broker, niente esecuzione live, niente capitale reale.
- **Non è un ottimizzatore di rendimento.** L'obiettivo non è battere il mercato; è osservare e misurare come stili decisionali diversi producano comportamenti diversi sugli stessi dati.
- **Non è un benchmark di LLM.** I provider non gareggiano tra loro: ognuno è abbinato a una persona e a un mercato che ne valorizzano le caratteristiche, non a un compito identico.

---

## Il pantheon

| Agente | Dominio mitologico | Strategia | Mercato | LLM |
|---|---|---|---|---|
| **Zeus** | Re del pantheon | Macro trend-following su indici | S&P 500, Nasdaq, EuroStoxx | Anthropic — `claude-opus-4-7` |
| **Hermes** | Messaggero, velocità | Momentum intraday / scalping | FX major (EUR/USD, USD/JPY) | Ollama — `llama3.1:8b` |
| **Athena** | Saggezza, strategia | Value + mean reversion | Equity europee large-cap | OpenAI — `gpt-4o` |
| **Apollo** | Profezia, luce | Forecast su cicli stagionali | Commodities (oro, petrolio, gas) | Google — `gemini-2.5-pro` |
| **Ares** | Guerra, aggressività | Breakout aggressivo, leva | Crypto majors (BTC, ETH, SOL) | Anthropic — `claude-sonnet-4-6` |
| **Poseidon** | Profondità, mari | Contrarian su mercati emergenti | EM equity / EM FX | OpenAI — `gpt-4o-mini` |
| **Hades** | Mondo sotterraneo, ombre | Short selling / volatility | Inverse ETF, VIX, put options | Google — `gemini-2.5-flash` |
| **Dionysus** | Caos, ebbrezza | Sentiment / meme-driven | Meme stocks, altcoin minori | Ollama — `qwen2.5:7b` |
| **Artemis** | Cacciatrice, precisione | Sniper su setup tecnici stretti | Small/mid-cap US, ETF settoriali | Anthropic — `claude-haiku-4-5` |
| **Hephaestus** | Fabbro, costruttore | Quant factor / rotazione settoriale | ETF settoriali e factor | Ollama — `llama3.1:70b` |

Le assegnazioni sono il punto di partenza: la regola invariabile è che **modelli, strategie e mercati restino diversificati** tra gli agenti, perché è da quella diversità che nasce il valore osservativo dell'arena.

---

## Architettura

### Modello concettuale: l'agente in due strati

Ogni divinità a runtime è la composizione di tre componenti che non si confondono mai:

```
┌──────────────────────────────────────────────────────────────────────┐
│  PantheonAgent (es. Zeus)                                            │
│                                                                      │
│  ┌─────────────────────────┐         ┌──────────────────────────┐    │
│  │ Strategy / Skill kit    │  ─────► │ pydantic_ai.Agent        │    │
│  │ codice deterministico   │         │ modello + system prompt  │    │
│  │ (indicatori, statistiche│         │ + tool calling sui tool  │    │
│  │  pure, regole tecniche) │         │   del kit                │    │
│  └─────────────────────────┘         └──────────────────────────┘    │
│            ▲                                    │                    │
│            │                                    ▼                    │
│   MarketFeed (finestra di prezzi)         Decision tipata            │
│                                           (action, qty, reasoning,   │
│                                            confidence)               │
└──────────────────────────────────────────────────────────────────────┘
```

- **Strato deterministico (Strategy / Skill kit)**: codice puro Python che calcola segnali e indicatori. Riproducibile a parità di input, testabile in isolamento, totalmente indipendente da qualsiasi LLM. È qui che vive la regola tecnica della divinità (per Zeus: regime macro + forza di lungo + correlazioni intermarket; per Hermes: microstruttura + breakout intraday + burst di volatilità).
- **Strato cognitivo (`pydantic_ai.Agent`)**: il modello LLM riceve la finestra di mercato e ha accesso ai tool del proprio skill kit. **Decide autonomamente quali tool invocare, in che ordine, e come combinarne gli output** per produrre una `Decision` tipata. Pydantic AI valida lo schema dell'output e fa retry automatico in caso di errore di parsing.
- **MarketFeed**: fornisce ad ogni tick una finestra di dati (storici o sintetici).

Questa separazione è **il cuore di Pantheon**: la strategia non decide da sola con un `if SMA20 > SMA50 then BUY`. Il modello *ragiona* sopra le primitive analitiche che noi abbiamo costruito, e questo ragionamento è ciò che rende ogni divinità cognitivamente diversa dalle altre.

### Composizione del system prompt

Il system prompt che arriva al modello **non è scritto per intero in nessun file**. Viene composto a runtime concatenando tre pezzi:

```
1. llm/prompts/_base.md                    invarianti (regole contest, schema Decision, vincoli inderogabili)
2. llm/prompts/<dio>.md                    persona (identità, stile cognitivo, voce, esempi)
3. descrizione auto-generata dello skill   estratta dalle docstring dei tool registrati
   kit a disposizione dell'agente
```

Modificare le regole del contest = un solo file (`_base.md`). Modificare la voce di una divinità = un solo file (`<dio>.md`). Aggiungere una skill al kit = il prompt si aggiorna da solo.

### Sistema di alias dei modelli

In `config/agents.yaml` la sezione `models:` definisce **alias logici** (es. `claude_opus`, `ollama_llama8b`, `gemini_pro`). Ogni agente referenzia un alias, mai un provider/modello diretto:

```yaml
models:
  claude_opus:    { provider: anthropic, model: claude-opus-4-7,   temperature: 0.3 }
  ollama_llama8b: { provider: ollama,    model: llama3.1:8b,       temperature: 0.4 }

agents:
  zeus:
    llm: claude_opus           # ← alias
  hermes:
    llm: ollama_llama8b        # ← alias
```

Cambiare modello a un singolo agente = una riga. Aggiornare la versione di Claude Opus per *tutti* gli agenti che usano `claude_opus` = una riga. Non ci sono provider hard-coded sparsi nel codice.

---

## Stack tecnico e perché

| Componente | Scelta | Motivazione |
|---|---|---|
| Linguaggio | **Python 3.11+** | Standard de facto per quant/finance; ergonomia con Pydantic; asyncio maturo. |
| Framework agenti | **Pydantic AI** | Provider-agnostic (Anthropic/Google/OpenAI/Ollama out-of-the-box), output **type-safe** via Pydantic (niente parsing fragile su free-text), tool calling nativo per il pattern skill kit, retry automatici su validation error. Alternative scartate: **Claude Agent SDK** (vincola a un solo provider), **CrewAI / AutoGen** (orientati a dialogo agente-agente, qui inutile: gli dei sono competitori isolati), **LangGraph** (sovradimensionato per la milestone 1, riconsiderato per agenti con flussi multi-step in futuro). |
| Validazione dati | **Pydantic** | Contratti runtime tra strati (`Decision`, `Signal`, `PortfolioState`); raddoppia come schema per Pydantic AI senza sforzo. |
| Serie storiche | **pandas** + **numpy** | Standard per finestre rolling, manipolazione di OHLCV, allineamento temporale. |
| Indicatori tecnici | **`ta`** | Indicatori puri Python (RSI, MACD, ATR, Donchian, ecc.) senza dipendenze C. Scartato `ta-lib` per la complessità di installazione (compilazione di una libreria C). |
| Persistenza | **SQLite** + **SQLAlchemy** | SQLite: zero-setup, file portable, perfetto per backtest single-user; il file *è* il backtest replayable. SQLAlchemy: livello ORM agnostic, così il passaggio a Postgres in futuro non richiede riscrivere il livello dati. |
| Configurazione agenti | **PyYAML** | Registro agenti human-readable; più adatto del JSON per file con commenti e prosa multilinea. |
| Dashboard | **Streamlit** + **Plotly** | Dashboard in puro Python: nessun server JS, nessun bundler, nessuna API REST in milestone 1 — Streamlit legge direttamente dal DB. Iterazione UI rapidissima. Scartati Flask+React (overhead) e Gradio (orientato a demo ML, non a dashboard finanziarie). |
| Provider LLM cloud | **anthropic**, **google-genai**, **openai** | Pydantic AI li usa internamente; li dichiariamo esplicitamente in `pyproject.toml` per chiarezza e per permettere tool che li usino direttamente. |
| Modelli locali | **ollama** | Esecuzione locale di Llama / Qwen / altri: zero costo per call, riservatezza completa, nessun rate limit. Ideale per gli agenti ad alta frequenza (Hermes) e per dry-run senza spendere. |
| Variabili d'ambiente | **python-dotenv** | Caricamento di `.env` per API key in dev locale. |
| Backend HTTP | *(nessuno per ora)* | Streamlit accede direttamente al DB. Aggiungeremo **FastAPI** solo quando passeremo da backtest storico a paper-trading live, perché solo allora servirà un servizio sempre attivo. |
| Test | **pytest** + **pytest-asyncio** | Standard Python; supporto nativo per i test async richiesti dagli agenti Pydantic AI. |
| Lint / type | **ruff** + **mypy** | Ruff: lint veloce e formatter unico. Mypy: contratti rispettati alla compilazione, importante quando il codice manipola oggetti tipati come `Decision` e `Signal`. |

---

## Determinismo e riproducibilità

Il backtest deve essere **riproducibile**: due esecuzioni sugli stessi dati devono dare gli stessi risultati. Ma vogliamo anche che il modello abbia **agency reale**, non sia un mero narratore. Il compromesso è su tre livelli:

1. **Lo strato deterministico è davvero deterministico.** Strategy e skill kit sono funzioni pure: stessi input → stessi output, sempre. Test di regressione in isolamento.
2. **Temperatura zero su tutti i provider.** Per Anthropic/Google/OpenAI: `temperature: 0`. Per Ollama: `temperature: 0` + `seed` fisso.
3. **Cache delle chiamate LLM.** Ogni chiamata viene chiavata su `hash(agent_name, market_state, prompt_version)`. In replay del backtest le decisioni vengono ricaricate dal cache, non rigenerate. Questo serve sia alla riproducibilità sia al contenimento dei costi.

Il flag `PANTHEON_DRY_RUN=true` salta del tutto le chiamate LLM e produce motivazioni-template; serve per i test rapidi del motore senza spendere token.

---

## Persistenza e dashboard

Tutto vive in un singolo file SQLite (default: `data/pantheon.db`):

- ticks di mercato simulati / caricati;
- decisioni generate da ogni agente (action, qty, reasoning, confidence, timestamp);
- snapshot di portafoglio post-tick;
- ranking calcolato.

La dashboard Streamlit legge dallo stesso file, in sola lettura, e mostra:

- **Classifica** live degli agenti;
- **Feed motivazioni** scorrevole (l'aspetto più importante: leggere come ogni dio giustifica le proprie scelte);
- **Dettaglio agente**: equity curve, trade list, parametri della strategia, modello LLM, kit di skill;
- **Mercato**: serie storiche dei simboli usati.

Non c'è nessun layer HTTP intermedio: Streamlit → SQLite. Aggiungeremo FastAPI solo se e quando passeremo a esecuzione live.

---

## Struttura del progetto

```
trading_agents/
├── agents/                    un modulo per divinità (sottile: solo composizione)
│   └── base.py                classe PantheonAgent (Strategy + LLM Agent + Market)
├── strategies/                logica deterministica
│   ├── base.py                interfaccia Strategy
│   ├── trend_following.py     ┐
│   ├── momentum.py            │  strategie monolitiche (v0)
│   └── ...                    ┘
│   └── skills/                libreria di skill atomiche (v1, pattern skill kit)
│       ├── macro.py           regime, trend strutturale, intermarket, drawdown
│       ├── momentum.py        microstruttura, breakout, vol burst
│       ├── valuation.py       zscore, mean reversion anchor
│       ├── seasonal.py        decomposizione stagionale, fase del ciclo
│       ├── volatility.py      ATR adattivo, vol-of-vol, regime di vol
│       └── ...
├── llm/                       configurazione modelli e prompt
│   ├── prompts/
│   │   ├── _base.md           regole condivise (contest, schema Decision, vincoli)
│   │   ├── zeus.md            ┐
│   │   ├── hermes.md          │  persona testuale per ogni divinità
│   │   └── ...                ┘
│   └── prompt_builder.py      compone _base + persona + descrizione skill kit
├── markets/                   data feed
│   ├── synthetic.py           generatore di serie sintetiche per backtest iniziali
│   ├── equities.py            ┐
│   ├── fx.py                  │  feed reali (fase successiva)
│   ├── crypto.py              │
│   └── commodities.py         ┘
├── engine/                    motore della simulazione
│   ├── backtest.py            runner tick-per-tick
│   ├── portfolio.py           gestione capitale, posizioni, P&L
│   ├── ledger.py              schema SQLite + scrittura/lettura
│   └── ranking.py             metriche e classifica
├── dashboard/                 frontend Streamlit
│   └── app.py
├── config/
│   └── agents.yaml            registro agenti (alias modelli + persona + strategia + kit + mercato)
├── tests/
├── pyproject.toml
├── .env.example
├── .gitignore                 esclude AITL/, segreti, artefatti
├── README.md
├── TODO.md                    roadmap a fasi, aggiornato man mano
└── CLAUDE.md                  guida per istanze future di Claude Code
```

---

## Regole del contest

- **Capitale iniziale identico** per ogni agente (default: 100.000 USD), configurabile in `agents.yaml`.
- Ogni tick l'agente sceglie tra `BUY` / `SELL` / `HOLD` e produce un oggetto `Decision` con: `action`, `quantity`, `reasoning` (motivazione testuale onesta), `confidence` (auto-stima sincera 0–1).
- **Persistenza completa**: ogni trade, ogni reasoning, ogni snapshot di portafoglio è scritto su SQLite con timestamp.
- **Ranking** basato su rendimento totale, drawdown massimo, stabilità e qualità qualitativa delle motivazioni.
- **HOLD è una decisione legittima**. L'inazione consapevole è preferibile all'azione immotivata.

Il dettaglio completo dei vincoli operativi (incluso il divieto di inventare dati, l'obbligo di usare i tool prima di decidere, le soglie di reasoning) sta in `llm/prompts/_base.md`, dove vive in forma di system prompt condiviso che ogni agente riceve.

---

## Stato attuale

Il progetto è in fase di **scaffolding**: la struttura, le convenzioni e la documentazione esistono; il codice di motore, strategie e skill è ancora da scrivere. La roadmap completa è in `TODO.md`.

Stato per macro-area:

| Area | Stato |
|---|---|
| Documentazione di progetto | ✅ README, CLAUDE, TODO |
| Scaffold cartelle e `pyproject.toml` | ✅ |
| Persona dei piloti (Zeus, Hermes) | ✅ markdown completi |
| Persona delle altre 8 divinità | ⏳ stub con sezioni TODO |
| Strategia / skill kit | ⏳ da scrivere |
| Motore di backtest | ⏳ da scrivere |
| Persistenza SQLite | ⏳ da scrivere |
| Dashboard Streamlit | ⏳ da scrivere |

**Milestone 1**: backtest end-to-end di Zeus + Hermes su una settimana di dati sintetici, persistenza completa su SQLite, dashboard Streamlit funzionante. Validato questo, espandiamo agli altri 8.

---

## Eredità da AITL

La cartella `AITL/` adiacente è un **progetto separato** (AI Trading League, repository indipendente con il proprio `.git`) ed è **esclusa** da questo repo via `.gitignore`. Pantheon eredita da AITL il *concetto* del contest — agenti che competono, motivazioni testuali per ogni trade, capitale uguale per tutti, ranking osservabile — ma non condivide codice, infrastruttura né stack tecnico:

| | AITL | Pantheon |
|---|---|---|
| Stack backend | Node.js + Express | Python + Pydantic AI |
| Frontend | HTML/CSS/JS statico (Aruba) | Streamlit |
| Deploy | Railway + GitHub Actions FTP | Locale (per ora) |
| Provider LLM | Singolo | Multi-provider con alias |
| Strategie | Hard-coded nel codice agente | Skill kit + LLM tool calling |

Pantheon non è un fork né un porting di AITL: è una rilettura indipendente della stessa idea, con un'architettura cognitiva più ambiziosa.

---

## Quickstart

Il backtest runner non è ancora implementato. Il prossimo passo concreto è in `TODO.md` (Fase 2 — domini core). Quando il codice sarà pronto:

```bash
pip install -e ".[dev]"
cp .env.example .env          # compila le API key dei provider che userai
pytest                        # test della logica deterministica (no LLM call)
python -m engine.backtest     # backtest end-to-end (placeholder, da implementare)
streamlit run dashboard/app.py
```

---

## Documenti correlati

- **`TODO.md`** — roadmap a fasi, stato avanzamento, decisioni di design prese.
- **`CLAUDE.md`** — guida operativa per istanze di Claude Code che lavorano sul repository.
- **`config/agents.yaml`** — registro canonico: nulla di un agente esiste se non è qui.
- **`llm/prompts/_base.md`** — regole invariabili che ogni agente deve rispettare.
- **`llm/prompts/<dio>.md`** — voce e personalità di ciascuna divinità.
