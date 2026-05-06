# Trading Agents — Pantheon

Arena simulata di agenti di trading autonomi, ciascuno ispirato a una divinità del pantheon greco. Ogni agente ha una **personalità**, una **strategia operativa**, un **mercato di riferimento** e un **modello LLM** distinti — l'obiettivo è osservare come scelte architetturali diverse producano comportamenti di mercato diversi, non prevedere il mercato reale.

> Nota: la cartella `AITL/` adiacente a questo progetto è un repository separato (AI Trading League) e viene ignorata via `.gitignore`. Il progetto Pantheon è indipendente.

---

## Filosofia

1. **Trasparenza** — ogni decisione (BUY/SELL/HOLD) è accompagnata da una motivazione testuale generata dall'agente.
2. **Determinismo per strategia, varietà per modello** — la strategia tecnica è riproducibile a parità di dati; il modello LLM aggiunge interpretazione qualitativa (sentiment, news, contesto macro).
3. **Pluralismo dei provider** — non si vincola il sistema a un solo fornitore di LLM: il framework deve poter orchestrare modelli Anthropic, OpenAI, Google, xAI, Mistral, DeepSeek, Cohere e modelli locali (Ollama / vLLM).
4. **Modularità** — strategia, fonte dati, modello LLM e mercato sono componenti disaccoppiati e sostituibili.

---

## Il Pantheon (proposta iniziale)

| Agente | Dominio mitologico | Strategia | Mercato | LLM proposto |
|---|---|---|---|---|
| **Zeus** | Re degli dèi | Macro trend-following su indici | S&P 500, Nasdaq, EuroStoxx | Anthropic — `claude-opus-4-7` |
| **Hermes** | Messaggero, velocità | Momentum intraday / scalping | FX major (EUR/USD, USD/JPY) | Ollama locale — `llama-3.1-8b` (basso costo, alta frequenza) |
| **Athena** | Saggezza, strategia | Value + mean reversion | Equity europee large-cap | OpenAI — `gpt-4o` |
| **Apollo** | Profezia, luce | Forecast su cicli stagionali | Commodities (oro, petrolio, gas) | Google — `gemini-2.5-pro` |
| **Ares** | Guerra, aggressività | Breakout aggressivo, leva alta | Crypto majors (BTC, ETH, SOL) | Anthropic — `claude-sonnet-4-6` |
| **Poseidon** | Profondità, mari | Contrarian su mercati emergenti | EM equity / EM FX | OpenAI — `gpt-4o-mini` |
| **Hades** | Mondo sotterraneo, nascosto | Short selling / volatility | Inverse ETF, VIX, put options | Google — `gemini-2.5-flash` |
| **Dionysus** | Caos, ebbrezza | Sentiment / meme-driven | Meme stocks, altcoin minori | Ollama locale — `qwen2.5-7b` |
| **Artemis** | Cacciatrice, precisione | Sniper su setup tecnici stretti | Small/mid-cap US, ETF settoriali | Anthropic — `claude-haiku-4-5` |
| **Hephaestus** | Fabbro, costruttore | Quant factor / rotazione settoriale | ETF settoriali e factor | Ollama locale — `llama-3.1-70b` (se disponibile) |

Le assegnazioni sono un punto di partenza: si possono variare in fase di iterazione. La regola è che **modelli e strategie restino diversificati** tra agenti. Provider attualmente disponibili: **Anthropic, Google Gemini, OpenAI, Ollama locale**.

---

## Stack tecnico

- **Linguaggio**: Python 3.11+
- **Multi-agent framework**: [Pydantic AI](https://ai.pydantic.dev/) — provider-agnostic (Anthropic/Gemini/OpenAI/Ollama out-of-the-box) e output type-safe via Pydantic models
- **Dati & strategie quant**: `pandas`, `numpy`, `pandas-ta` (indicatori tecnici)
- **Persistenza**: SQLite (sviluppo) → eventualmente Postgres
- **Frontend / dashboard**: **Streamlit** (legge dallo stesso DB del backtest engine)
- **Backend HTTP**: nessuno per la prima milestone (Streamlit chiama Python direttamente). FastAPI verrà aggiunto solo se passeremo a paper-trading live
- **Test**: `pytest`

## Architettura (bozza)

```
trading_agents/
├── agents/                    # un modulo per ogni divinità
│   ├── base.py                # interfaccia astratta Agent (Pydantic AI Agent + Strategy)
│   ├── zeus.py
│   ├── hermes.py
│   └── ...
├── strategies/                # logica tecnica deterministica riusabile
│   ├── base.py                # classe astratta Strategy
│   ├── trend_following.py
│   ├── mean_reversion.py
│   ├── momentum.py
│   └── ...
├── llm/                       # configurazione modelli Pydantic AI
│   ├── registry.py            # mapping nome-logico → Model di Pydantic AI
│   └── prompts/               # system prompts per ogni divinità
├── markets/                   # data feed per mercato (storico + sintetico)
│   ├── synthetic.py           # generatore di serie sintetiche per backtest iniziali
│   ├── equities.py
│   ├── fx.py
│   ├── crypto.py
│   └── commodities.py
├── engine/                    # orchestrazione del contest
│   ├── backtest.py            # runner principale tick-per-tick
│   ├── portfolio.py
│   ├── ledger.py              # storico trade + reasoning su SQLite
│   └── ranking.py
├── dashboard/                 # frontend Streamlit
│   └── app.py
├── config/
│   ├── agents.yaml            # mapping agente → strategia + LLM + mercato
│   └── settings.example.env
├── tests/
├── README.md
├── TODO.md
└── .gitignore
```

L'idea è che `agents/<dio>.py` sia sottile: combina una `Strategy` deterministica (segnali tecnici), un `Agent` di Pydantic AI (per generare la motivazione testuale) e un `MarketFeed`, tutti definiti in `config/agents.yaml`. Così possiamo rimescolare combinazioni di strategia/modello/mercato senza toccare codice.

---

## Prima milestone

**Backtest storico (anche su dati sintetici) di 2 agenti pilota su una settimana di dati**, con persistenza completa su SQLite e visualizzazione su Streamlit (classifica, equity curve, feed motivazioni). Validato questo, espandiamo al pantheon completo.

---

## Regole del contest (eredità AITL, riadattate)

- Capitale iniziale identico per ogni agente (default: 100.000).
- Ogni tick l'agente sceglie tra `BUY`, `SELL`, `HOLD` con: simbolo, quantità, prezzo, timestamp, **motivazione**, valore portafoglio post-operazione.
- Ranking basato su: valore totale, rendimento %, drawdown massimo, qualità delle motivazioni.
- Persistenza su DB (SQLite locale → Postgres in produzione).

---

## Quickstart

Da definire dopo lo scaffolding iniziale. Vedi `TODO.md` per i prossimi passi.
