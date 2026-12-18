# Povero e senza biga

Cercavoli per viaggi improvvisati ed extreme low cost: più aeroporti di partenza, più aeroporti di arrivo, andata e ritorno indipendenti.

**[⬇ Scarica l'app per Windows](https://github.com/locohub-it/povero-senza-biga/releases/latest)**

## Perché

I siti più famosi gestiscono male la ricerca con più aeroporti di partenza **e** di arrivo. Se vivi tra due aeroporti e vuoi andare in una regione con altri due scali comodi, finisci a fare 4 ricerche a mano e a confrontare i risultati a occhio.

Qui indichi N aeroporti di partenza e M di arrivo e l'app li incrocia tutti. Andata e ritorno sono cercati come **sole andate indipendenti**: puoi partire da un aeroporto e rientrare in un altro, anche con compagnie diverse. Alla fine l'app abbina andate e ritorni compatibili e ti mostra le migliori combinazioni A/R per prezzo totale.

## Funzioni

- **Multi-aeroporto**: fino a 6 aeroporti di partenza e 6 di arrivo, tutti incrociati in una sola ricerca. Puoi partire da un aeroporto e rientrare in un altro, anche con compagnie diverse.
- **Viaggi a tappe**: con il **+** accanto all'arrivo aggiungi altre tappe (es. Bari → Milano → Torino → Bari).
- **Calendario con i prezzi** (spuntando «Date flessibili»): ogni giorno è colorato in verde (economico), grigio (nella media) o arancio (caro).
- **Filtri orari** su partenza e arrivo, separati per andata e ritorno. Esempio: "arrivo entro le 20:00" per fare il check-in. Se imposti solo "entro le X", gli arrivi tra mezzanotte e le 05:00 vengono esclusi.
- **Scali lunghi = città gratis**: gli scali lunghi sono evidenziati e c'è il filtro "solo scali lunghi" (soglia predefinita 6 ore).
- Scali massimi, durata minima/massima dello scalo, durata massima del viaggio e **prezzo massimo dell'intero viaggio**.
- **Migliori combinazioni** di andata e ritorno per prezzo totale, con il link per prenotarle insieme quando compagnia e aeroporti coincidono.
- **Dove dormire**: prezzi reali di ostelli e B&B da Google Hotels, con la distanza dall'aeroporto, più link già filtrati a Hostelworld, Booking.com, Airbnb e Couchsurfing.
- Tema **chiaro/scuro** (Catppuccin) automatico o a scelta.
- **App per Windows** con doppio clic, oppure sito con password condivisa per gli amici.

## Screenshot

| Ricerca | Calendario con i prezzi |
|---|---|
| ![Ricerca multi-aeroporto](docs/screenshots/01-ricerca.png) | ![Calendario con i giorni economici in verde](docs/screenshots/02-calendario.png) |
| **Migliori combinazioni A/R** | **Dove dormire** |
| ![Combinazioni di andata e ritorno](docs/screenshots/03-combinazioni.png) | ![Alloggi economici con distanza dall'aeroporto](docs/screenshots/04-alloggi.png) |

<p align="center"><img src="docs/screenshots/05-mobile.png" alt="Versione mobile, tema scuro" width="280"></p>

## Come funziona e limiti

- I voli arrivano da **Google Flights** tramite la libreria open source [fast-flights](https://github.com/AWeirdDev/flights). Non è un'API ufficiale e non serve nessuna chiave. Può smettere di funzionare se Google cambia la pagina.
- Usalo con moderazione: parallelismo e numero massimo di query per ricerca sono limitati (`MAX_CONCURRENCY`, `MAX_QUERIES`) e i risultati restano in cache 30 minuti, per non farsi bloccare da Google.
- I prezzi sono **indicativi**: si prenota sul sito della compagnia o su Google Flights, usando il link presente in ogni risultato.
- I prezzi degli alloggi vengono da **Google Hotels** (stesso metodo dei voli): non sono tutte le strutture disponibili, per le altre ci sono i link già filtrati.

## Avvio in locale (macOS/Linux)

Serve Python 3.12 o superiore.

```bash
git clone https://github.com/locohub-it/povero-senza-biga.git
cd povero-senza-biga

# con uv
uv venv && source .venv/bin/activate
uv pip install -r requirements-dev.txt

# oppure con venv
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

cp .env.example .env
uvicorn app.main:app --reload --env-file .env
```

Apri <http://localhost:8000>.

L'app legge le variabili d'ambiente, non il file `.env` direttamente: per questo si usa `--env-file .env` (funziona perché `uvicorn[standard]` include `python-dotenv`). In alternativa: `set -a; source .env; set +a`.

Con `APP_PASSWORD` vuota non c'è nessun login: va bene in locale, non in rete.

### Variabili d'ambiente

| Variabile | Default | Descrizione |
|---|---|---|
| `APP_PASSWORD` | vuota | password condivisa; vuota = nessun login |
| `SECRET_KEY` | `dev-secret-change-me` | chiave per firmare il cookie di sessione, usane una lunga e casuale |
| `CURRENCY` | `EUR` | valuta dei prezzi |
| `LANGUAGE` | `it` | lingua richiesta a Google Flights |
| `MAX_CONCURRENCY` | `4` | query in parallelo verso Google |
| `MAX_QUERIES` | `48` | query massime per singola ricerca |
| `CACHE_TTL_MINUTES` | `30` | durata della cache dei risultati |

## App per Windows (doppio clic)

Per chi non vuole server né Docker: scarica `PoveroSenzaBiga.exe` dalla pagina
[Releases](https://github.com/locohub-it/povero-senza-biga/releases) e aprilo con un doppio clic.
Si apre una finestra con il sito; chiudendola si chiude tutto.

- Niente password: ognuno usa la propria copia e cerca dalla propria connessione.
- Tema chiaro/scuro come Windows (o scelto con il pulsante in alto).
- Tema e ultima ricerca restano salvati in `%LOCALAPPDATA%\PoveroSenzaBiga`.
- Al primo avvio Windows può mostrare «Windows ha protetto il PC» perché l'app non è firmata:
  **Ulteriori informazioni → Esegui comunque**.
- Serve WebView2, già presente su Windows 10 aggiornato e Windows 11.

L'exe viene creato da GitHub Actions (`.github/workflows/windows-app.yml`) a ogni modifica;
per pubblicare una nuova versione nelle Releases:

```bash
git tag v0.2.0 && git push --tags
```

Per provarlo dai sorgenti: `pip install -r desktop/requirements-desktop.txt` e
`python desktop/launcher.py`.

## Docker

```bash
cp .env.example .env
# modifica .env: almeno APP_PASSWORD e SECRET_KEY
docker compose up -d --build
```

Il sito risponde su `http://localhost:8000` (cambia la porta con `HOST_PORT` in `.env`).

## Proxmox: container LXC (consigliato)

`scripts/proxmox-create-lxc.sh` crea un container **LXC Debian 12** e ci installa l'app con Python e systemd (niente Docker). **Non richiede KVM**: funziona anche se la virtualizzazione è disattivata nel BIOS o se Proxmox gira dentro un'altra VM (errore *"KVM virtualisation configured, but not available"*). È anche più leggero di una VM.

Sull'host Proxmox, come root:

```bash
curl -fsSLO https://raw.githubusercontent.com/locohub-it/povero-senza-biga/main/scripts/proxmox-create-lxc.sh
less proxmox-create-lxc.sh     # leggilo prima di eseguirlo
SSH_PUBKEY='ssh-ed25519 AAAA... tu@computer' bash proxmox-create-lxc.sh
```

Alla fine stampa l'indirizzo del sito, la password di root del container (generata, se non passi `ROOT_PASSWORD`) e verifica che il sito risponda. Senza `APP_PASSWORD` il sito è aperto senza login.

| Variabile | Default | Descrizione |
|---|---|---|
| `CTID` | primo libero | ID del container |
| `CT_NAME` | `povero-senza-biga` | hostname |
| `STORAGE` | `local-lvm` | storage del disco |
| `TEMPLATE_STORAGE` | `local` | dove scaricare il template Debian |
| `BRIDGE` / `VLAN_TAG` | `vmbr0` / vuoto | rete |
| `IP_CIDR` / `GATEWAY` / `DNS` | `dhcp` / vuoto / vuoto | IP statico, es. `192.168.1.50/24` |
| `MEMORY` / `SWAP` / `CORES` / `DISK_SIZE` | `1024` / `512` / `1` / `6` (GB) | risorse |
| `SSH_PUBKEY` / `SSH_KEY_FILE` | vuoto | chiavi pubbliche autorizzate per root |
| `ROOT_PASSWORD` | generata | password di root del container |
| `APP_PASSWORD` | vuota | password del sito; vuota = nessun login |
| `APP_PORT` | `8000` | porta del sito |

Comandi utili dall'host: `pct enter <CTID>` (shell), `pct exec <CTID> -- /usr/local/bin/psb-update` (aggiorna all'ultima versione), `pct exec <CTID> -- journalctl -u povero-senza-biga -f` (log).

## Proxmox: VM con Docker (richiede KVM)

`scripts/proxmox-create-vm.sh` crea su Proxmox VE una VM **Debian 12** dall'immagine cloud ufficiale, la configura con **cloud-init**, installa **Docker**, clona questo repository e avvia l'app con Docker Compose. Mette il file `.env` in `/opt/psb/.env` (con `SECRET_KEY` casuale), abilita l'avvio automatico della VM e installa il comando `psb-update`.

Sull'host Proxmox, come root:

```bash
curl -fsSLO https://raw.githubusercontent.com/locohub-it/povero-senza-biga/main/scripts/proxmox-create-vm.sh
less proxmox-create-vm.sh     # leggilo prima di eseguirlo
SSH_PUBKEY='ssh-ed25519 AAAA... tu@computer' bash proxmox-create-vm.sh
```

- Senza `APP_PASSWORD` il sito è **aperto, senza login** (va bene in rete di casa). Con `APP_PASSWORD='...'` chiede la password condivisa.
- `SSH_PUBKEY` è la tua chiave pubblica (contenuto di `~/.ssh/id_ed25519.pub` sul tuo computer) per entrare nella VM con `ssh psb@<ip>`. Se non c'è nessuna chiave, lo script genera una password per l'utente `psb` e la stampa alla fine (vale anche per la console Proxmox).
- Se qualcosa va storto lo script stampa `ERRORE:` con il comando e la riga che hanno fallito.

L'installazione richiede 3-6 minuti dopo l'avvio della VM.

Principali variabili (tutte opzionali):

| Variabile | Default | Descrizione |
|---|---|---|
| `VMID` | primo libero | ID della VM |
| `VM_NAME` | `povero-senza-biga` | nome/hostname |
| `STORAGE` | `local-lvm` | storage del disco |
| `SNIPPET_STORAGE` | `local` | storage con contenuto "snippets" per cloud-init (viene abilitato se manca) |
| `BRIDGE` | `vmbr0` | bridge di rete |
| `VLAN_TAG` | vuoto | tag VLAN |
| `MEMORY` | `1024` | RAM in MB |
| `CORES` | `1` | core CPU |
| `DISK_SIZE` | `8G` | dimensione disco |
| `IP_CIDR` | `dhcp` | `dhcp` oppure IP statico, es. `192.168.1.50/24` |
| `GATEWAY` | vuoto | obbligatorio con IP statico |
| `DNS` | vuoto | server DNS, es. `1.1.1.1` |
| `VM_USER` | `psb` | utente della VM |
| `SSH_PUBKEY` | vuoto | chiave pubblica SSH da autorizzare (testo) |
| `SSH_KEY_FILE` | vuoto | file di chiavi pubbliche da autorizzare (in più cerca in `/root/.ssh`) |
| `VM_PASSWORD` | vuota | password dell'utente della VM; se vuota e senza chiavi viene generata |
| `APP_PASSWORD` | vuota | password del sito; vuota = sito senza login |
| `HOST_PORT` | `8000` | porta esposta dalla VM |
| `REPO_URL` | questo repository | repository da clonare |
| `BRANCH` | `main` | branch da clonare |
| `START_ON_BOOT` | `1` | avvia la VM con l'host |

Esempio con IP statico:

```bash
VMID=210 IP_CIDR=192.168.1.50/24 GATEWAY=192.168.1.1 DNS=1.1.1.1 \
  bash proxmox-create-vm.sh
```

Dopo l'installazione, nella VM (`ssh psb@<ip>`):

- aggiornare all'ultima versione: `sudo psb-update` (git pull, rebuild, riavvio);
- avanzamento dell'installazione: `sudo tail -f /var/log/cloud-init-output.log`;
- log dell'app: `cd /opt/psb/app && docker compose logs -f`.

La configurazione, password inclusa, è in `/opt/psb/.env` nella VM e nello snippet cloud-init sull'host Proxmox: proteggili di conseguenza.

## Pubblicarlo online gratis

**GitHub Pages non va bene**: serve solo siti statici, mentre qui c'è un backend Python che interroga i voli. Alternative:

- **Render**: web service gratuito costruito dal `Dockerfile`. Si addormenta dopo un periodo di inattività, quindi la prima richiesta è lenta.
- **Fly.io**: deploy dal `Dockerfile` (`fly launch`); il container ascolta sulla porta indicata da `PORT` (default 8000). Verifica i limiti del piano gratuito in vigore.
- **VM di casa esposta con Cloudflare Tunnel o Tailscale Funnel**: gratis e senza aprire porte sul router. È la soluzione più comoda se hai già la VM Proxmox.

In ogni caso imposta `APP_PASSWORD` e una `SECRET_KEY` casuale (per esempio `openssl rand -hex 32`): senza password chiunque può usare le tue query verso Google.

## Struttura del progetto

```
app/
  main.py       API FastAPI e pagine (login, index)
  search.py     ricerca N×M, flessibilità date, cache, combinazioni A/R
  filters.py    filtri su orari, scali, prezzo, durata
  flights.py    interrogazione di Google Flights e parsing dei risultati
  date_prices.py  prezzi per giorno del calendario
  roundtrip.py  link di prenotazione per andata/ritorno e multi-città
  stays.py      link di ricerca per gli alloggi
  hotel_prices.py  prezzi reali degli alloggi da Google Hotels
  auth.py       password condivisa e cookie di sessione
  cache.py      cache con scadenza
  config.py     configurazione da variabili d'ambiente
  data/airports.json   elenco aeroporti
scripts/
  proxmox-create-lxc.sh  crea il container LXC su Proxmox
  proxmox-create-vm.sh   crea la VM su Proxmox
  build_airports.py      rigenera airports.json
static/         interfaccia web (HTML/CSS/JS)
tests/          test pytest
Dockerfile, docker-compose.yml
```

## API

| Endpoint | Descrizione |
|---|---|
| `GET /api/airports?q=...` | cerca aeroporti per codice IATA, città o nome |
| `POST /api/search` | ricerca voli (andata, ritorno, filtri, combinazioni) |
| `GET /api/airports/{iata}` | un aeroporto dal codice IATA |
| `GET /api/date-prices?origins=...&destinations=...&start=...&end=...` | prezzo minimo per giorno (calendario) |
| `GET /api/stays?city=...&checkin=...&checkout=...` | link agli alloggi (opzionali `guests`, `max_price`, `country`, `continent`) |
| `GET /api/stays/prices?city=...&checkin=...&checkout=...` | prezzi reali degli alloggi da Google Hotels (opzionali `guests`, `country`) |
| `GET /api/me` | se serve la password e limite di query per ricerca |
| `GET /healthz` | controllo di stato |

## Test

```bash
source .venv/bin/activate
pytest -q
```

Senza attivare il venv: `.venv/bin/python -m pytest -q`.

## Aggiornare gli aeroporti

```bash
python scripts/build_airports.py
```

Rigenera `app/data/airports.json` dai dati di [OurAirports](https://ourairports.com/data/) (dominio pubblico) e aggiunge a ogni aeroporto il fuso orario (`tz`, richiede `timezonefinder` da `requirements-dev.txt`). `--add-tz` aggiunge solo il fuso al file esistente.

## Licenza

MIT.
