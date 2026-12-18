# Ricerca voli

Ultimo controllo sul codice: 9/12/2026 (115 test pytest passano, tutti offline).

## In breve

L'utente indica una catena di aeroporti (Da, A, "Poi verso", eventuale "Ritorno a"), una data per ogni volo e dei filtri.
Il backend cerca ogni volo come **sola andata** su Google Flights (nessuna API ufficiale, nessuna chiave), per ogni coppia
di aeroporti, e poi abbina i voli compatibili nelle "combinazioni" piu' economiche. Andata e ritorno sono due tappe
indipendenti (possono essere di compagnie e aeroporti diversi). Separato dalla ricerca c'e' il calendario con i prezzi
per giorno (`/api/date-prices`), che colora il selettore di date.

## Come funziona

### Backend (`app/`)

- `main.py`: endpoint e modelli di input (`SearchIn`, `LegIn`, `FiltersIn`). Dopo `run_search` aggiunge `result["airports"]`
  (dati degli aeroporti incontrati, per mostrare le citta').
- `search.py`: `run_search(req)` e' il cuore.
  - `TripLeg` = una tappa (origins, destinations, date, filters). `origins` vuoto = destinazioni della tappa precedente.
    `SearchRequest`: legs, flex_days (0-3), adults, min_hours_at_destination (default 3), max_total_price.
  - `plan_queries` fa il prodotto cartesiano origini x destinazioni x giorni (salta origine == destinazione).
    Se il totale supera `settings.max_queries` (48) solleva `TooManyQueries` (HTTP 422). Massimo `MAX_TRIP_LEGS = 5` tappe.
  - `_run_queries`: una query = un `search_one_way`; parallelismo limitato da un semaforo (`max_concurrency`, 4),
    pausa casuale 0,1-0,6 s prima di ogni chiamata, fino a 3 tentativi (`RETRY_DELAYS = (2.0, 5.0)`, l'attesa e'
    fuori dal semaforo). Una query fallita finisce in `errors` e NON blocca le altre.
  - `_dedupe` per `Itinerary.key` (numeri di volo + orari), poi `filters.accepts`, poi ordinamento per prezzo e durata.
  - `build_chains`: per ogni tappa prende i 30 voli piu' economici (`pool`), costruisce le catene con beam di 400,
    vincolo "ogni volo parte almeno `min_hours_at_destination` ore dopo l'arrivo del precedente" (confronto in UTC, vedi `timezones.py`), restituisce le prime 30
    (`max_combos`). Per ogni catena: `total`, `keys`, `nights`, `same_airport_connections`, `returns_home`,
    `same_airline`, `links`. Servono almeno 2 tappe, altrimenti nessuna combinazione.
  - `price_calendar`: prezzo minimo per giorno tra i voli trovati (campo `calendar` di ogni tappa).
  - Nel risultato `legs[i].itineraries` contiene al massimo 60 voli piu' quelli usati dalle combinazioni anche se oltre il limite.
- `flights.py`: `search_one_way(origin, destination, date, adults, hints)` scarica la pagina di Google Flights con `primp`
  (impersona Chrome) e il cookie di consenso `CONSENT_COOKIE`; estrae lo script `ds:1`; `parse_payload` ha un parser
  proprio perche' quello di `fast-flights` ignora la lista "migliori voli" (dove stanno spesso Ryanair & co.).
  Dataclass `Segment`, `Layover`, `Itinerary` (`to_dict` e' cio' che vede il frontend). `describe_unexpected_page`
  spiega se Google ha messo anti-robot / cookie / altra pagina. `GoogleHints` = filtri passati a Google.
- `filters.py`: `FlightFilters.accepts(itinerary)` (filtro preciso al minuto) e `google_hints()` (versione larga, a ore).
  Fasce a cavallo della mezzanotte sono ammesse nel filtro ma NON passate a Google.
- `roundtrip.py`: `chain_links` costruisce i link di prenotazione: A/R su Google Flights, link diretto Ryanair
  (solo voli diretti e compagnie del gruppo Ryanair `RYANAIR_CODES`), multi-citta' su Google Flights; nessun link se
  gli aeroporti non combaciano (biglietti separati).
- `date_prices.py`: `fetch_date_prices(origins, dests, start, end, adults)` per il calendario (vedi sotto).
- `timezones.py`: gli orari dei voli sono locali senza fuso (cosi' li da Google). `enough_gap(arrivo, aeroporto di arrivo,
  partenza, aeroporto di partenza, gap)` li converte in UTC col fuso IANA di ciascun aeroporto (`zoneinfo`, libreria
  standard; `tzdata` in `requirements.txt` per Windows e immagini slim) e confronta. Se uno dei due aeroporti non ha `tz`
  o il fuso non e' valido, ricade sugli orari locali senza errori. Usato solo da `build_chains`.
- `cache.py`: `TTLCache` in memoria, thread-safe, max 2000 elementi (si sfoltisce per scadenza, poi il piu' vecchio).
- `config.py`: variabili d'ambiente `CURRENCY`, `LANGUAGE`, `MAX_CONCURRENCY`, `MAX_QUERIES`, `CACHE_TTL_MINUTES`.

### Endpoint

| Endpoint | Cosa fa |
|---|---|
| `POST /api/search` | ricerca completa (body `SearchIn`); 422 se troppe query, 400 per dati non validi |
| `POST /api/combine` | combinazione scelta a mano: body `{itineraries: [un volo per tappa, come da /api/search], adults, min_hours_at_destination}` (2-5 voli); risponde come una combinazione (`total`, `nights`, `links`...) piu' `problems` (avvisi se i voli non si incastrano o il margine e' corto: la mostra comunque). 400 se i voli non sono validi |
| `GET /api/date-prices?origins=A,B&destinations=C&start=&end=&adults=` + opzionali `depart_from`, `depart_to`, `arrive_from`, `arrive_to` (HH:MM), `max_stops` | prezzo minimo per giorno (sola andata); con le opzioni solo i voli dentro quelle fasce/scali (il frontend le legge dai filtri del volo e le manda sempre). 400 se un orario non e' valido. Max 6 codici per lato (`_codes`), 400 se codici/date non validi, 502 se `DatePricesError` |
| `GET /api/airports?q=&limit=` | autocompletamento (codice IATA esatto, poi "inizia con" per citta'/nome, poi "contiene"; a parita' prima L, M, S) |
| `GET /api/airports/{iata}` | un aeroporto, 404 se sconosciuto |
| `GET /api/me`, `/healthz` | `{auth_required, max_queries}` (limite query da `MAX_QUERIES`, usato dal frontend) / stato |

Con `APP_PASSWORD` impostata tutti gli `/api/*` chiedono login (401), eccetto `/healthz`.

### Calendario prezzi (`date_prices.py`)

Usa `SearchDates` della libreria `flights` (modulo `fli`, 0.11+): Google ha spento il vecchio servizio "calendar graph",
quindi si scarica la pagina di Google Flights di OGNI giorno (in parallelo, con limite di frequenza della libreria).
Fasce orarie e scali massimi come `GoogleHints` (ore intere: 19:30 diventa 20); le fasce le applica `fli` sui voli letti.
Una ricerca per COPPIA di aeroporti, per ogni giorno si tiene il minimo. Intervallo massimo `MAX_DAYS = 61`, date passate
portate a oggi. Cache 6 ore (500 elementi), risultati vuoti non in cache. Lock globale: una ricerca di calendario alla volta.

### Aeroporti (`app/data/airports.json`)

4007 aeroporti con servizio di linea e codice IATA, campi: `iata, name, city, country` (nome inglese, es. "Italy"),
`cc, continent, lat, lon, size` (L/M/S), `tz` (nome IANA, es. "Europe/Rome", calcolato offline da lat/lon con `timezonefinder`; esposto anche da `/api/airports`). Generato da `scripts/build_airports.py` (dati OurAirports, dominio pubblico);
`SERVED_CITY` nello script corregge la citta' servita (MXP -> Milano, BVA -> Paris, STN -> London...) e `clean_city`
toglie province e dettagli. Va rigenerato solo a mano: `python scripts/build_airports.py` (richiede internet e `timezonefinder`, che sta solo in `requirements-dev.txt`); `python scripts/build_airports.py --add-tz` aggiunge/aggiorna solo `tz` nel file esistente senza scaricare nulla.
`main.airports()` lo carica una volta (`lru_cache`) e aggiunge il campo `_s` per la ricerca (non esposto da `_public`).

### Frontend (`static/app.js`, `static/index.html`)

- `index.html`: form `#search-form` con `#stops` (caselle aeroporti), `#dates`, `#adults`, `#minhours`,
  `#filters-box` (`#max-total` + pannelli `#fpanels`), `#estimate`, `#progress`, `#results`. Il resto e' testo informativo.
- Caselle: `makeChipField` (chip + autocompletamento su `/api/airports`, max `MAX_CHIPS = 6`), `stops[]`, `retBox`,
  `retOn`, `legsCodes()`, `MAX_LEGS = 5`. Con 2 caselle (Da, A) l'A/R e' sottinteso e le date si scelgono con un
  calendario unico (`rangePicker`); con piu' caselle compare "Ritorno a" e ogni volo ha un `datePicker`. La X sul
  ritorno chiede conferma (`confirmDialog`, `askNoReturn`), "Aggiungi ritorno" lo ripristina.
- Due modi di scegliere le date: di base un calendario semplice (un mese, senza prezzi, nessuna chiamata); con la casella
  "Date flessibili" (`#flex`, ricordata in `localStorage` `psb_flex`) il calendario grande (due mesi sul desktop) carica e colora i
  prezzi. Ogni apertura del calendario A/R riparte dalla scelta dell'andata.
- Calendario: `renderCalendar2`, `monthPrices` (chiama `/api/date-prices`, cache di pagina `priceCache`, una richiesta
  copre 2 mesi), `paintPrices` colora verde/grigio/arancio per terzili.
- Filtri: `filterPanel(dir, title)` uno per volo; `buildFilters` li converte (ore -> minuti per scalo e durata).
- Invio: `collectForm`, `onSubmit` (valida, salva in `localStorage` chiave `psb_form` versione `v: 3`, `migrateForm`
  converte i formati vecchi), POST `/api/search`. `estimate` mostra "~N ricerche" (avviso oltre `maxQueries`, letto da `GET /api/me` all'avvio; ripiego 48 se la chiamata fallisce).
- Risultati, in ordine: liste dei voli (con piu' tappe ogni volo ha il pulsante "Scegli"), "La tua combinazione" (`mineBox`: quando c'e' un volo per tappa chiama `/api/combine`), "Migliori combinazioni" automatiche (`renderCombos`, pulsante "Usa questi voli" che seleziona i loro voli), poi "Dove dormire". `comboCard` disegna ogni scheda. Il volo scelto resta visibile anche oltre i primi 6. `itineraryList` (6 voli, poi "mostra tutti";
  ordinamenti prezzo/durata/partenza/scalo piu' lungo), `itineraryRow`, `layoverBadges` (badge "citta' gratis" se
  scalo >= soglia).

## Stato e lavori aperti

- Funziona: multi-aeroporto, tappe fino a 5, A/R con calendario prezzi, filtri per volo, prezzo massimo dell'intero viaggio,
  combinazioni con link di prenotazione, retry e diagnosi degli errori di Google.
- Il frontend manda sempre `flex_days: 0` (menu "Flessibilita'" tolto): il backend sa ancora fare +-1..3 giorni
  (`flex_days`, `legs[].calendar`, testati) ma nessuno lo usa. Il frontend non ha piu' la sezione "Prezzi per giorno" ne' il filtro per giorno.
- `FiltersIn.max_price` (prezzo massimo per singolo volo) esiste nell'API ma l'interfaccia non lo invia: usa solo
  `max_total_price`.
- Nessun test sul JavaScript. Non coperti dai test: `search_one_way` e `fetch_date_prices` con rete vera,
  la scelta tra link A/R e multi-citta' lato interfaccia.

## Regole

- Andata e ritorno restano sole andate indipendenti: non passare a una ricerca "round-trip" di Google.
- Ogni volo e' una richiesta separata a Google: tenere bassi `MAX_CONCURRENCY` / `MAX_QUERIES` per non farsi bloccare.
- Una query fallita si segnala in `errors` ma non fa fallire la ricerca; la tappa senza voli = nessuna combinazione.
- I filtri sono doppi: a Google arrivano indicazioni larghe (ore), il filtro preciso lo applica sempre `accepts`.
- "Arrivo entro X" senza "dalle" esclude gli arrivi prima delle 05:00 (`EARLIEST_SENSIBLE_ARRIVAL`).
- Il prezzo massimo del viaggio scarta anche i singoli voli che da soli lo superano; se nessuna combinazione ci sta,
  `stats.cheapest_over_budget` dice quanto costa la piu' economica.
- Il frontend non ricalcola nulla di ricerca: mostra cio' che manda il backend (anche la combinazione scelta a mano passa da `/api/combine`). Le chiavi `localStorage` sono
  `psb_form`, `psb_budget`, `psb_flex`, `psb-theme`: cambiare il formato di `psb_form` richiede di aggiornare `migrateForm`.
- Prezzi indicativi: si prenota sempre sul sito della compagnia o su Google Flights.

## Trappole note

- Dipende da Google, senza API ufficiale: puo' rompersi a ogni cambio di pagina (`fast-flights==3.1.0`, `flights==0.11.1`
  fissati in `requirements.txt`). Se il calendario resta senza prezzi, controllare per prima cosa se c'e' una `flights` piu' nuova.
- Dall'IP del container Google puo' mostrare anti-robot o 429: l'errore e' leggibile nei messaggi e nei log
  (`povero.flights`). Il campo `retryable` di `FlightSearchError` esiste ma nessun codice lo mette a False: si ritenta sempre.
- La cache dei voli e' in memoria del processo: si perde al riavvio e vale 30 min (`CACHE_TTL_MINUTES`). La chiave
  e' (query, adulti, filtri-hint), non include valuta e lingua. Anche i risultati vuoti restano in cache.
- Gli orari restano locali senza fuso ovunque, tranne nel margine tra due voli (UTC). "N notti" (`nights`), "+1 giorno",
  filtri a fasce orarie e ordinamento per partenza usano apposta date/ore locali. Un aeroporto aggiunto a mano ad
  `airports.json` senza `tz` torna al confronto locale.
- Il calendario fa una pagina per giorno e per coppia di aeroporti: 4 coppie x 61 giorni ~25 s; con 6x6 e' molto lento.
  Aeroporti non presenti nell'enum di `fli` vengono saltati in silenzio.
- Il calendario prezzi e la ricerca sono due fonti diverse (anche con le fasce orarie: ore intere nel calendario, minuti esatti nella ricerca): i prezzi colorati possono non coincidere con i voli trovati.
- I voli con `price = None` non entrano nelle combinazioni e un filtro prezzo li scarta.
