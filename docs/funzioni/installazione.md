# Installazione, avvio, aggiornamento

## In breve
App FastAPI + JS vanilla (Python 3.12). La versione in uso gira in un container LXC (numero 104) sul server Proxmox
sempre acceso: http://192.168.0.78:8000. Non gira sul Mac ne' sul mini PC. Sul Mac si avvia solo per provare.

## Come funziona
**Avvio locale (Mac)**, dalla cartella del repo, con il venv gia' presente in `.venv`:
```
source .venv/bin/activate
uvicorn app.main:app --reload --env-file .env      # poi http://localhost:8000
```
Prima volta: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements-dev.txt && cp .env.example .env`.
L'app legge variabili d'ambiente, non `.env` da sola: per questo `--env-file .env`. Senza `.env` parte lo stesso
con i valori di default (nessuna password). Controllo di stato: `GET /healthz`.

**Test** (offline, nessuna chiamata di rete). Comando verificato (108 passati):
```
.venv/bin/python -m pytest -q
```
Funziona anche `pytest -q` col venv attivo: `pytest.ini` in radice imposta `pythonpath = .` e `testpaths = tests`.
Con il venv non attivo `pytest` non e' nel PATH: usare `.venv/bin/python -m pytest`.

**Docker** (`Dockerfile`, `docker-compose.yml`): immagine `python:3.12-slim`, utente non root `psb`, porta 8000
(`PORT` per cambiarla dentro il container), healthcheck su `/healthz`. Compose legge `.env` (obbligatorio, `env_file`)
e pubblica `${HOST_PORT:-8000}:8000`.
```
cp .env.example .env     # impostare almeno APP_PASSWORD e SECRET_KEY
docker compose up -d --build
```
`.dockerignore` esclude `.venv`, `tests`, `scripts`, `.env`.

**Proxmox, container LXC** (quello in uso): `scripts/proxmox-create-lxc.sh`, da lanciare come root sull'host Proxmox.
Crea un LXC Debian 12 non privilegiato (no KVM, no Docker), clona il repo in `/opt/psb/app`, venv in `/opt/psb/venv`,
configurazione in `/opt/psb/.env` (SECRET_KEY casuale), servizio systemd `povero-senza-biga`, utente di sistema `psb`,
comando `/usr/local/bin/psb-update`. Variabili utili: `CTID`, `CT_NAME`, `STORAGE`, `IP_CIDR`, `GATEWAY`, `APP_PASSWORD`,
`APP_PORT`, `SSH_PUBKEY` (tabella completa nel README). Comandi dall'host:
- shell: `pct enter 104`
- log: `pct exec 104 -- journalctl -u povero-senza-biga -f`

**Proxmox, VM con Docker**: `scripts/proxmox-create-vm.sh` (richiede KVM): VM Debian 12 con cloud-init, Docker, repo in
`/opt/psb/app`, `.env` in `/opt/psb/.env`, `psb-update` (git pull + `docker compose up -d --build`). Non e' quella in uso.

**COME SI AGGIORNA LXC 104 dopo una modifica**
1. Committare e fare push su `origin/main` (il container fa `git pull` da GitHub, non vede il Mac). Decide il coordinatore.
2. Sull'host Proxmox (come root): `pct exec 104 -- /usr/local/bin/psb-update`
   Oppure, una volta sola, `scripts/psb-autoupdate-setup.sh` (comando nel file): un timer nel container controlla GitHub ogni 2
   minuti e lancia `psb-update` solo se c'e' un commit nuovo. Da li' in poi basta il push.
   (fa `git pull --ff-only` come utente `psb`, `pip install -r requirements.txt`, `systemctl restart povero-senza-biga`,
   poi stampa l'ultimo commit). Dentro il container basta `psb-update`.
3. Controllo: `http://192.168.0.78:8000/healthz` risponde, e il commit stampato e' quello atteso.
Non e' automatico: nessun webhook o timer. Se il push non e' fatto, il container resta alla versione vecchia.

**Pubblicazione online** (README, sezione "Pubblicarlo online gratis"): GitHub Pages no (serve il backend). Opzioni:
Render (dal `Dockerfile`, si addormenta), Fly.io (`fly launch`, usa `PORT`), oppure la macchina di casa esposta con
Cloudflare Tunnel o Tailscale Funnel. Sempre con `APP_PASSWORD` e `SECRET_KEY` casuale. Nessuna di queste e' configurata nel repo.

**Aggiornare gli aeroporti**: `python scripts/build_airports.py` (scarica da OurAirports, serve internet e `pip install -r requirements-dev.txt` per `timezonefinder`) rigenera
`app/data/airports.json`, compreso il fuso `tz` di ogni aeroporto (`--add-tz` aggiunge solo il fuso al file esistente). Poi test, commit, `psb-update`; l'exe Windows contiene lo stesso file e si ricostruisce da solo al push.

**Variabili d'ambiente** (solo nomi; default in `app/config.py`, letti una volta all'avvio, quindi dopo ogni cambio serve riavvio):
`APP_PASSWORD` (vuota = nessun login; usata da `app/auth.py`), `SECRET_KEY` (firma il cookie `psb_session`, 30 giorni),
`CURRENCY`, `LANGUAGE`, `MAX_CONCURRENCY`, `MAX_QUERIES`, `CACHE_TTL_MINUTES`.
Solo Docker: `HOST_PORT` (compose), `PORT` (Dockerfile). Percorsi pubblici senza login: `/login`, `/static/style.css`,
`/healthz`, `/favicon.svg`. Esempio dei nomi: `.env.example`. Sul LXC il file vero e' `/opt/psb/.env`.

## Stato e lavori aperti
- LXC 104 / 192.168.0.78:8000 e' la versione in uso. Non verificato da qui (niente ssh): quale commit ci gira,
  se e' stato creato davvero con `proxmox-create-lxc.sh` (il percorso `/opt/psb/app` e `psb-update` vengono da quello script),
  se `APP_PASSWORD` e' impostata.
- Il commit `bfff402` ("percorso completo di psb-update con pct exec") conferma che l'aggiornamento avviene via `pct exec`.
- Il worktree `.claude/worktrees/server-minipc-check-71fef8` e' una copia dello stesso commit `9ee2a56`, senza note utili.
- Mancano: aggiornamento automatico del LXC, backup, HTTPS (rete di casa, accesso senza TLS).

## Regole
- Provare in locale (test + avvio) prima di aggiornare il LXC; il LXC e' l'unico "live".
- Nessun valore segreto in file o documenti: solo nomi di variabili. Il file `.credentials/` e `.env` non vanno su git.
- Il README e' la fonte dettagliata delle tabelle di variabili dei due script Proxmox.

## Trappole note
- `pytest` senza venv attivo non e' nel PATH: usare `.venv/bin/python -m pytest`.
- Senza `--env-file .env` l'avvio locale ignora `.env`.
- `APP_PASSWORD` vuota = sito aperto: ok in rete di casa, mai su internet.
- `psb-update` usa `git pull --ff-only`: fallisce se nel container ci sono modifiche locali o la storia e' divergente.
- Il `.dockerignore` esclude `scripts`: `build_airports.py` non e' nell'immagine Docker.
