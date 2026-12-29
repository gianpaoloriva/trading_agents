# Maratona

Un comitato di agenti Claude che aiuta a gestire un portafoglio personale nello stile FinanzaWorld:
lungo periodo, metodo, gradualità, con una punta sulle obbligazioni. Niente stop loss e niente
operazioni a breve termine.

**Gli agenti propongono, tu decidi.** Il sistema non è collegato a nessuna banca o broker e non può
inviare ordini.

## Come si usa

Serve [uv](https://docs.astral.sh/uv/). Apri Claude Code in questa cartella e usa:

| Comando | Cosa fa |
|---|---|
| `/profilo` | Raccoglie i tuoi desideri e il tuo portafoglio |
| `/consiglio` | Riunisce il comitato e prepara proposte motivate |
| `/analizza ENI.MI` | Parere su un solo strumento |
| `/controllo` | Verifica mensile secondo il Metodo |
| `/decidi P0001 approvata` | Registra la tua decisione. Solo tu puoi avviarlo |

## Il comitato

| Agente | Compito |
|---|---|
| `stratega` | Quanto in liquidità, obbligazioni, azioni/ETF |
| `custode-metodo` | Disciplina sulle posizioni aperte |
| `analista-azioni` | 4 Filtri, Frullatore, valore intrinseco |
| `analista-obbligazioni` | Rendimento netto, duration, scadenze, emittenti |
| `analista-etf` | La base diversificata |
| `avvocato-del-diavolo` | Prova a smontare ogni proposta prima che arrivi a te |

## Come è fatto

```
.claude/agents/   i sei agenti            .claude/skills/   i cinque comandi
conoscenza/       il metodo distillato    config/           soglie, con la loro fonte
maratona/         i calcoli (Python)      portafoglio/      i tuoi dati, esclusi da git
```

Gli agenti ragionano, Python fa i conti. Le soglie stanno solo in `config/metodo.yaml`, dove ogni
numero dice se viene da FinanzaWorld o se è una scelta nostra (`[NOSTRA]`).

## Da dove vengono i dati

| Dato | Fonte | Stato |
|---|---|---|
| Prezzi e bilanci di azioni ed ETF | Yahoo Finance (non ufficiale) | attivo |
| Tassi, curva euro, decennale italiano, inflazione | BCE | attivo |
| Prezzi delle singole obbligazioni | Copiati a mano dalla banca | manuale |
| Bilanci oltre 4-5 anni, notizie | Ricerca web degli agenti | attivo |

## Limiti

- Non è consulenza finanziaria. Gli agenti possono sbagliare, anche con tono sicuro.
- Il calcolatore obbligazionario gestisce solo tasso fisso e zero coupon.
- Il fisco è semplificato: verificalo con la banca o il commercialista.
- Il valore intrinseco è una stima molto sensibile alle ipotesi.
- Le strategie non sono state verificate su dati storici.
