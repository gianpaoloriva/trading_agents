# TODO — Trading Agents Pantheon

Lista ordinata dei prossimi passi. Spuntare man mano. Ogni voce dovrebbe restare atomica e completabile in una singola sessione.

---

## Decisioni prese

- **Stack**: Python 3.11+
- **Multi-agent**: Pydantic AI (provider-agnostic, output type-safe)
- **Provider LLM**: Anthropic, Google Gemini, OpenAI, Ollama locale
- **Frontend**: Streamlit (legge direttamente dal DB della simulazione, niente FastAPI per la milestone 1)
- **Persistenza**: SQLite
- **Prima milestone**: backtest storico, anche su **dati sintetici**, con 2 agenti pilota
- **Determinismo**: la **strategia** (segnali tecnici) è deterministica; l'**LLM** produce solo la motivazione qualitativa

---

## Fase 0 — Setup repo (questa sessione)

- [x] `.gitignore` con esclusione di `AITL/` e dei tipici file Python/Node/segreti
- [x] `README.md` con filosofia, pantheon e architettura proposta
- [x] `TODO.md` (questo file)
- [x] Stack confermato (Python + Pydantic AI + Streamlit)
- [x] `git init` nella root `trading_agents/` e primo commit

## Fase 1 — Scaffolding minimo

- [x] Struttura cartelle come da `README.md` (`agents/`, `strategies/`, `llm/`, `markets/`, `engine/`, `dashboard/`, `config/`, `tests/`)
- [x] `pyproject.toml` con dipendenze: `pydantic-ai`, `anthropic`, `google-genai`, `openai`, `ollama`, `pandas`, `numpy`, `ta`, `sqlalchemy`, `pyyaml`, `python-dotenv`, `streamlit`, `plotly`, `pytest`
- [x] `.env.example` con placeholder per `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `OLLAMA_HOST`
- [x] `config/agents.yaml` con i 10 agenti del pantheon (Zeus + Hermes attivi, gli altri `enabled: false`)

## Fase 2 — Domini core

- [ ] `markets/synthetic.py` — generatore di serie sintetiche (random walk + trend + volatilità configurabili) per testare il motore senza dipendere da API esterne
- [ ] `strategies/base.py` — `Strategy` astratta: input `MarketWindow` → output `Signal(action, confidence, indicators_snapshot)`
- [ ] `strategies/trend_following.py` — SMA fast/slow crossover
- [ ] `strategies/momentum.py` — ROC + RSI
- [ ] `engine/portfolio.py` — capitale, posizioni, P&L mark-to-market
- [ ] `engine/ledger.py` — schema SQLite (`agents`, `trades`, `portfolio_snapshots`, `reasonings`, `market_ticks`) e funzioni di scrittura/lettura
- [ ] `agents/base.py` — `Agent` che combina `Strategy` (deterministica) + `pydantic_ai.Agent` (per la motivazione) e produce un `Decision` Pydantic validato

## Fase 3 — Due agenti pilota end-to-end

- [ ] **Zeus** — trend-following su serie sintetica "indice azionario", LLM Anthropic
- [ ] **Hermes** — momentum su serie sintetica "FX", LLM Ollama locale (default: `llama-3.1-8b`)
- [ ] `engine/backtest.py` — runner che ciclicizza `tick → strategy.signal → llm.reasoning → portfolio.apply → ledger.write` per ogni agente
- [ ] Smoke test: 1 settimana di dati sintetici (es. 1 tick = 1 ora), entrambi gli agenti, ranking finale stampato a console
- [ ] Verifica qualitativa che le motivazioni siano coerenti con i segnali tecnici

## Fase 4 — Dashboard Streamlit

- [ ] `dashboard/app.py` con tab: **Classifica**, **Feed motivazioni**, **Dettaglio agente** (equity curve + lista trade), **Mercato**
- [ ] Auto-refresh leggero (ogni N secondi rilegge da SQLite)
- [ ] Pagina "Pantheon" con scheda mitologica + strategia + LLM per ogni divinità

## Fase 5 — Espansione del pantheon

- [ ] Implementare gli 8 agenti rimanenti, uno alla volta, ognuno con la sua combinazione strategia + LLM + mercato
- [ ] Per ognuno: test che a parità di dati la **strategia** dia lo stesso `Signal` (determinismo)
- [ ] Aggiungere strategie mancanti: `mean_reversion`, `breakout`, `contrarian`, `volatility`, `factor_rotation`, `sentiment` (mock per ora)

## Fase 6 — Dati reali

- [ ] Sostituire/affiancare il generatore sintetico con feed storici reali. Default proposti:
  - Equity → `yfinance`
  - FX → Twelve Data o `yfinance` (cross majors)
  - Crypto → Binance public API o CoinGecko
  - Commodities → `yfinance` (futures continuous)
- [ ] Cache locale dei dati su parquet/SQLite per replay deterministico

## Fase 7 — Hardening & osservabilità

- [ ] Modalità "dry run" senza chiamate LLM (motivazione template) per debugging veloce
- [ ] Cache delle risposte LLM su input identico (evitare costi su backtest replay)
- [ ] Metriche per agente: rendimento %, drawdown max, hit rate, Sharpe approssimato, costo LLM totale
- [ ] Logging strutturato JSON per ogni `Decision`

## Fase 8 — Live paper trading (futuro, non bloccante)

- [ ] Aggiungere FastAPI come servizio separato che esegue il loop in continuo
- [ ] Streamlit passa da "leggere DB" a "leggere DB + chiamare API stato"
- [ ] Connessioni WebSocket ai feed live
