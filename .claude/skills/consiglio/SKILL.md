---
name: consiglio
description: Riunisce il comitato di agenti e prepara proposte motivate sul portafoglio. Usare quando l'utente chiede cosa fare, dove investire, come ribilanciare o come impiegare una somma.
---

# Riunione del comitato

Richiesta: $ARGUMENTS

1. `uv run maratona quadro`, `uv run maratona registro` e `uv run maratona tassi` in parallelo. Se
   mancano i file, usa la skill `profilo`. Se ci sono ATTENZIONE sui prezzi, risolvile prima.
2. Avvia in parallelo `stratega` e `custode-metodo`.
3. In base a ciò che emerge, avvia in parallelo solo gli specialisti necessari:
   `analista-obbligazioni`, `analista-azioni` (uno per titolo, massimo tre), `analista-etf`.
4. Riduci a massimo cinque proposte. "Non fare nulla" è sempre un'alternativa valida.
5. Passa le proposte a `avvocato-del-diavolo` senza dirgli quale preferisci. Correggi o elimina.
6. Per ogni proposta superstite scrivi `portafoglio/proposte/AAAA-MM-GG-nome.yaml` sul modello di
   `config/esempi/proposta.yaml`, poi `uv run maratona proponi FILE`. Un BLOCCO non si aggira
   cambiando i dati: si cambia o si scarta la proposta.
7. Salva il verbale in `portafoglio/consigli/AAAA-MM-GG.md`.

## Risposta all'utente

Prima la sintesi in due righe. Poi una tabella con id, cosa, importo, perché, rischio principale,
fiducia. Poi i disaccordi tra agenti, senza nasconderli, e i dati mancanti. Chiudi chiedendo quali
proposte approva, rifiuta o rimanda. La decisione è solo sua: non registrarla al suo posto.
