# povero-senza-biga — istruzioni repo

App web per trovare voli economici (sola andata, andata/ritorno, calendario dei prezzi) e dove
dormire vicino all'aeroporto. Backend FastAPI (`app/`), frontend HTML/CSS/JS senza framework
(`static/`), app Windows con pywebview (`desktop/`), test pytest (`tests/`).
Il `README.md` e' la guida pubblica per chi scarica il progetto da GitHub, non istruzioni per Claude.
L'utente non e' programmatore: ogni consegna e' un file intero, mai un frammento da incollare.

## Ambienti

| | Dove | Indirizzo |
|---|---|---|
| **prova** | Mac, in locale | `source .venv/bin/activate && uvicorn app.main:app --reload --env-file .env` → http://localhost:8000 |
| **in uso** | container LXC 104 sul server Proxmox sempre acceso (non Mac, non mini PC) | http://192.168.0.78:8000 |

- Ogni modifica si prova prima in locale e con i test: `.venv/bin/python -m pytest -q`
  (il `pytest` nudo scritto nel README non trova il modulo `app`).
- Il container scarica il codice da GitHub: per aggiornarlo serve prima il push su `main`, poi
  dall'host Proxmox `pct exec 104 -- /usr/local/bin/psb-update` (git pull + librerie + riavvio).
  Dettagli e trappole in `docs/funzioni/installazione.md`.
- Valori segreti (password Proxmox, `APP_PASSWORD`, chiavi) solo in `.credentials/` e `.env`,
  entrambi esclusi da git: mai nei documenti o nei commit.

## Git

Un solo branch, `main` (github.com/locohub-it/povero-senza-biga). Commit e push solo quando
un pezzo funziona in locale e i test passano, con un messaggio che dice cosa funziona ora.

## Come si lavora: coordinatore e manovali

- La sessione principale coordina: capisce, decide, progetta, verifica, fa i commit.
- Codice, ricerche nei file e controlli li fa l'agente globale `manovale` (Sonnet); Haiku per i
  lavori puramente meccanici. Progetto piccolo: niente agenti `dev-*` ne' CLAUDE.md per cartella.
- Ogni brief dice: cosa fare, quale documento di `docs/funzioni/` leggere, come si verifica,
  cosa non toccare. Chi finisce un lavoro aggiorna il documento della funzione che ha toccato.

## Dove sta cosa

| Documento | Contenuto |
|---|---|
| `docs/funzioni/ricerca-voli.md` | Ricerca voli, andata/ritorno, calendario prezzi, filtri, cache, aeroporti |
| `docs/funzioni/alloggi.md` | Pannello "Dove dormire", prezzi hotel, distanza dall'aeroporto |
| `docs/funzioni/app-windows.md` | Eseguibile Windows (pywebview) e build automatica su GitHub |
| `docs/funzioni/installazione.md` | Avvio locale, test, Docker, Proxmox LXC/VM, aggiornamento del 104, aeroporti |

**Regola dei documenti**: scrivono lo stato attuale, non un diario. Una regola cambiata si
riscrive al suo posto; la storia resta in git. Una sezione oltre ~300 righe va divisa.
