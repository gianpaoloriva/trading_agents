---
name: decidi
description: Registra la decisione dell'utente su una proposta.
argument-hint: P0001 approvata|rifiutata|rimandata [nota]
disable-model-invocation: true
---

# Decisione dell'utente

Decisione: $ARGUMENTS

1. Mostra la proposta da `uv run maratona registro`. Se id o esito mancano o sono ambigui, chiedi.
2. `uv run maratona decidi ID ESITO --nota "..."`, con la nota nelle parole dell'utente.
3. Se approvata, prepara i dati da inserire in banca: strumento, ISIN, quantità, ordine con limite di
   prezzo. L'ordine lo invia l'utente.
4. Il portafoglio si aggiorna solo quando l'utente comunica l'eseguito (skill `profilo`).
