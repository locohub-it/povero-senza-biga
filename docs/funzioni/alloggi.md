# Alloggi ("Dove dormire")

Ultimo controllo sul codice: 9/12/2026 (108 test pytest passano, tutti offline).

## In breve

Per ogni destinazione del viaggio (e per gli scali lunghi) il sito mostra un pannello "Dove dormire" con due parti:
i **prezzi reali** letti da Google Hotels (struttura, tipo, valutazione, prezzo a notte, totale, foto, distanza
dall'aeroporto) e **link gia' filtrati** a Hostelworld, Booking.com, Airbnb, Google Hotels e Couchsurfing per le strutture
che Google non mostra. Il budget a notte filtra subito i risultati. Nessun database: tutto in memoria e nel browser.

## Come funziona

### Backend (`app/`)

- `hotel_prices.py` (prezzi reali): `search_stays(city, checkin, checkout, guests, country)` (bloccante, chiamata
  con `asyncio.to_thread` da `main.py`).
  - Lancia in parallelo (`ThreadPoolExecutor`) due ricerche su `https://www.google.com/travel/search` con le query
    `QUERIES = ["hotel economici {city}", "ostelli {city}"]`; `build_query` aggiunge "dal 3 dicembre 2026 al 10 dicembre 2026"
    (mesi in italiano, `MONTHS_IT`) e "per N adulti" se N > 1. Il paese si aggiunge alla citta' tranne che per Italia.
  - `_fetch` scarica con `primp` (impersona Chrome) e il cookie `CONSENT_COOKIE` importato da `flights.py`, `gl=it`.
  - `_payload` estrae il blocco `AF_initDataCallback({key: 'ds:0' ...})`; `_find_records` cerca ricorsivamente le liste che
    sembrano una struttura (`_is_record`: nome, coordinate, ecc.), `parse_hotels` ne ricava i campi.
  - `_stay_dates` legge le date a cui si riferiscono i prezzi: le strutture con date DIVERSE da quelle chieste vengono scartate
    (Google a volte ignora le date). `_prices` cerca prezzo a notte e totale nel blocco offerte.
  - Risultato: `{items, nights, currency, source_url}`. `items` ordinati per prezzo; stesso nome da due query = tiene il
    prezzo piu' basso. Campi di ogni item: `name, type, price, total, rating, reviews, description, image, lat, lon, url`.
  - Cache 6 ore, max 300 elementi, chiave (citta', paese, date, ospiti); i risultati vuoti NON si salvano.
  - Errore (`HotelSearchError`) solo se non c'e' nessuna struttura E almeno una query e' fallita; se una query va e l'altra no,
    si usa quella che e' andata.
- `stays.py` (link): `stay_links(city, checkin, checkout, guests, max_price, currency, country, continent)` restituisce 5
  dizionari `{provider, label, url, note}`: Hostelworld (`hostelworld_url`: serve paese + continente, altrimenti ricerca Google),
  Booking.com (tipi struttura ostello/B&B/guest house/homestay con i codici `BOOKING_*`, prezzo massimo, ordinati per prezzo),
  Airbnb (`room_types[]=Private room`, `price_max`), Google Hotels, Couchsurfing. `slugify` e `airbnb_place` preparano i testi.
- `config.py`: solo `CURRENCY` e `LANGUAGE` sono usati (per i link e per `hl`/`curr` verso Google).

### Endpoint

| Endpoint | Cosa fa |
|---|---|
| `GET /api/stays/prices?city=&checkin=&checkout=&guests=&country=` | prezzi reali (`search_stays`). 400 se date non valide o check-out <= check-in, 502 se Google Hotels non risponde. `guests` 1-9 |
| `GET /api/stays?city=&checkin=&checkout=&guests=&max_price=&country=&continent=` | i 5 link. `max_price` 1-1000 (default 40). Se manca `continent` ma c'e' `country`, lo ricava dal primo aeroporto di `airports.json` con quel paese (nome inglese) |

Con `APP_PASSWORD` impostata richiedono login come tutti gli `/api/*`.

### Frontend (`static/app.js`)

- `stayPanel({city, country, checkin, checkout, guests, inner, title, airport})` costruisce un pannello. Alla creazione
  chiama `/api/stays/prices` (una volta sola) e `/api/stays` (`load()`, rifatto a ogni cambio di budget).
- Budget a notte: campo numerico, salvato in `localStorage` chiave `psb_budget` (default 40, `getBudget`). Un cambio (con debounce
  500 ms) aggiorna TUTTI i pannelli aperti (`stayRefreshers`). Filtra lato browser i prezzi gia' scaricati
  (`x.price <= budget`); se nessuna struttura rientra mostra le 3 piu' economiche con avviso.
- Distanza dall'aeroporto: calcolata tutta nel browser con `kmBetween` (formula di Haversine) tra `lat/lon` dell'aeroporto
  (da `airports.json`, via `data.airports` o `apCache`) e `lat/lon` della struttura; si mostra con `fmtKm` ("✈ 12 km da BCN",
  in linea d'aria). Ordinamento "Prezzo piu' basso" / "Distanza minore" (`sortBy`). Se la struttura piu' vicina e' oltre
  15 km compare l'avviso "l'aeroporto e' fuori citta'". Il backend non calcola distanze.
- `hotelCard` disegna la scheda (foto, tipo, stelle, distanza, prezzo, totale per N notti, link a Google Hotels). Si
  mostrano 6 strutture, poi "Mostra tutte" e "Apri Google Hotels" (`source_url`).
- In `renderResults`: un pannello per ogni aeroporto di destinazione di ogni tappa, dal giorno di arrivo (`l.date`) alla
  data del volo successivo; per l'ultima tappa check-out = data + 1 giorno. Se l'ultima tappa e' il ritorno a casa
  (almeno una destinazione e' tra gli aeroporti di partenza della prima tappa) non si mostra nulla. Ospiti = adulti della ricerca.
- Scali lunghi: `layoverBadges` aggiunge il pulsante "Dove dormire" ai badge "citta' gratis"; `itineraryRow.onStay` apre un
  pannello "inner" nel dettaglio del volo (check-in = arrivo del segmento nello scalo, check-out = +1 giorno), una volta per scalo.
- `index.html`: la sezione `#dormire` e' solo testo informativo (ostelli, B&B, stanze private, divano).

## Stato e lavori aperti

- Funziona: prezzi reali da Google Hotels con filtro budget, distanza dall'aeroporto, ordinamento, link ai 5 siti.
- Coperto dai test: `parse_hotels` (anche scarto per date diverse e lettura prezzi in EUR/USD/GBP/CHF), `build_query`, endpoint `/api/stays/prices` (200, 400, 502),
  `/api/stays` (5 provider, Booking ordinato per prezzo, Airbnb stanza privata). NON coperti: `_fetch`/`search_stays` con rete,
  derivazione del continente, tutto il frontend.
- Nessun lavoro aperto annotato nel codice.

## Regole

- I prezzi reali vengono solo da Google Hotels (stesso metodo dei voli: pagina web letta, nessuna API): non sono tutte le
  strutture. L'interfaccia lo dichiara (avviso blu) e rimanda ai link; non togliere l'avviso.
- Si scartano le strutture con prezzi per date diverse da quelle richieste.
- Budget a notte "per l'intera sistemazione", predefinito 40.
- La distanza e' in linea d'aria, calcolata solo se l'aeroporto ha `lat`/`lon` (tutti nel file attuale).
- I link ai siti terzi sono costruiti a mano con parametri URL: nessuna chiamata a quei siti.
- Sia per le query a Google Hotels sia per `build_query`: la formula "hotel economici {city}" e' quella che Google accetta
  sempre con le date; "ostelli {city}" da sola con alcune citta' italiane non restituisce nulla, per questo ci sono entrambe.

## Trappole note

- `_prices` riconosce il prezzo a notte dal simbolo della valuta configurata (`CURRENCY_SYMBOLS`: EUR €, USD $, GBP £, CHF CHF)
  o dal codice a 3 lettere; per una valuta non in tabella usa il codice. Testo con un'altra valuta = prezzo non letto. Le query
  inoltre sono in italiano e con `gl=it`.
- Il lavoro e' su strutture dati interne di Google senza nomi (liste con indici fissi: `_get(r, 6)`, `r[1]`, `r[2][0]`...):
  e' la parte piu' fragile del progetto, puo' rompersi a ogni cambio di Google. I test usano un record finto costruito a mano
  in `tests/test_hotel_prices.py`: se Google cambia, vanno aggiornati insieme al parser.
- Dall'IP del server Google puo' rispondere con errori o pagine di verifica: l'utente vede "Prezzi degli alloggi non disponibili: ...",
  i link sotto restano comunque disponibili. I dettagli sono nei log (`povero.hotels`).
- Citta' omonime o nomi della citta' servita: si usa `city` di `airports.json` (es. MXP = "Milano", BVA = "Paris"), quindi una
  struttura puo' trovarsi lontana dall'aeroporto. Per questo c'e' la distanza. Il paese e' il nome inglese (es. "Spain"); serve
  anche a Hostelworld e Airbnb (`Barcelona--Spain`).
- Il budget cambia i link e il filtro ma NON rifa' la richiesta a Google Hotels: i prezzi scaricati sono quelli della prima volta.
- Il testo "tasse incluse" nel piede del pannello e' scritto nel JS e non e' verificato dal codice del parser.
- Booking: il parametro prezzo e' `price=EUR-min-<max>-1` (formato di Booking, il nome "min" e' fuorviante).
