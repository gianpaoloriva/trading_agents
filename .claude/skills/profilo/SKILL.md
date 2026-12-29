---
name: profilo
description: Raccoglie o aggiorna profilo, desideri e portafoglio dell'utente. Usare al primo avvio, quando l'utente fornisce il suo portafoglio (testo, CSV, Excel, screenshot) o comunica operazioni eseguite.
---

# Profilo e portafoglio

I file veri sono `portafoglio/profilo.yaml` e `portafoglio/portafoglio.yaml`, esclusi da git. I
formati sono in `config/esempi/`. Non scrivere mai dati personali fuori da `portafoglio/`.

1. Leggi ciò che esiste già. Chiedi solo ciò che manca, poche domande per volta.
2. Per il profilo servono: età, psicologia, riserva spese, risparmio annuo, orizzonte, punta sui bond,
   desideri, vincoli. Per la psicologia chiedi un fatto: cosa ha fatto l'ultima volta
   che il portafoglio ha perso il 20%?
3. Converti il portafoglio. Per azioni ed ETF trova il simbolo Yahoo e verificalo. Per le obbligazioni
   servono nominale, corso secco con data, cedola, scadenza, rating. Non inventare i campi mancanti:
   elencali e chiedi.
4. Mostra il riepilogo e fatti confermare prima di sovrascrivere un file esistente.
5. Esegui `uv run maratona quadro` e confronta il totale con quello della banca.
