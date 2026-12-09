# App Windows (PoveroSenzaBiga.exe)

## In breve
Versione desktop dell'app per Windows: un solo file `PoveroSenzaBiga.exe` (doppio clic, niente server né Docker).
Dentro c'è Python, il sito FastAPI e una finestra propria (pywebview). Nessuna password: ognuno usa la sua copia.
L'exe si costruisce da solo su GitHub Actions (non si compila sul Mac: serve Windows).

## Come funziona
File in `desktop/`:
- `desktop/launcher.py`: punto di ingresso. Mette `APP_PASSWORD` vuota, avvia uvicorn su una porta libera di
  `127.0.0.1` in un thread, aspetta `/healthz`, apre la finestra con `webview.create_window` (1280x880).
  Chiusa la finestra, ferma il server. Log in `%LOCALAPPDATA%\PoveroSenzaBiga\povero.log`; tema e ultima ricerca
  salvati in `%LOCALAPPDATA%\PoveroSenzaBiga\webview` (`private_mode=False`).
  Opzione `--selftest`: niente finestra, avvia il server, controlla `/`, `/static/app.js`, `/api/airports?q=bari`
  (deve dare BRI) e che `primp`, `curl_cffi`, `fli` siano importabili; esce con codice 0 se ok.
- `desktop/PoveroSenzaBiga.spec`: configurazione PyInstaller, exe unico, senza console (`console=False`), icona
  `desktop/icon.ico`. Include `static/`, `app/data/` e i dati di `fli` e `fast_flights`; esclude playwright, tkinter,
  matplotlib, pytest, IPython.
- `desktop/requirements-desktop.txt`: `-r ../requirements.txt` + `pywebview` + `pyinstaller`.
- `desktop/icon.ico`: icona. `desktop/make_icon.py` la rigenera (serve Pillow, non e' nei requirements).

Build automatica: `.github/workflows/windows-app.yml` ("App Windows"), su `windows-latest`, Python 3.12.
- Parte su: push su `main` (ignora le modifiche a `**.md`, `scripts/**`, `Dockerfile`, `docker-compose.yml`),
  push di un tag `v*`, avvio manuale (`workflow_dispatch`, tab Actions di GitHub).
- Passi: `pip install -r desktop/requirements-desktop.txt`, `pyinstaller --noconfirm desktop/PoveroSenzaBiga.spec`,
  prova `dist\PoveroSenzaBiga.exe --selftest` (se fallisce la build e' rossa), carica l'artefatto.
- Produce: artefatto `PoveroSenzaBiga-windows` (`dist/PoveroSenzaBiga.exe`), scaricabile dalla pagina del run in
  GitHub Actions (github.com/locohub-it/povero-senza-biga).
- Con un tag `v*` pubblica anche l'exe nelle Releases (link del README: `.../releases/latest`).
  Nuova versione: `git tag v0.2.0 && git push --tags` (decide il coordinatore, e' un push).

Prova dai sorgenti: `pip install -r desktop/requirements-desktop.txt` poi `python desktop/launcher.py`
(su Mac serve comunque pywebview funzionante; il percorso dati usa `XDG_DATA_HOME` o `~/.local/share`).

## Stato e lavori aperti
- Introdotta nei commit `1ccb38a` e `9ee2a56`. Il tag `v0.1.0` e' su GitHub (punta a `1ccb38a`): la Release con l'exe
  dovrebbe esistere, ma non verificato (serve GitHub). Le modifiche successive sono solo documentazione/README.
- Exe non firmato: Windows mostra "Windows ha protetto il PC" (Ulteriori informazioni, Esegui comunque).
- Serve WebView2 (gia' presente su Windows 10 aggiornato e 11).
- Non verificato qui: l'esito reale delle build su GitHub (non accessibile in sola lettura da questo ambiente).

## Regole
- Il codice di `app/` e `static/` e' lo stesso del server: una modifica li' cambia anche l'exe al prossimo push su `main`.
- Cosa nuova che l'app importa (libreria, cartella di dati): aggiungerla a `requirements.txt` e, se serve a
  PyInstaller, a `datas`/`hiddenimports` nel `.spec`; poi aggiornare `selftest` in `launcher.py`.
- Il `selftest` e' la rete di sicurezza della build: se si aggiunge una libreria nativa, va importata li'.
- Niente segreti: la versione desktop non ha password.

## Trappole note
- Senza console `sys.stdout/stderr` sono `None`: `launcher.py` li reindirizza su `os.devnull` prima di uvicorn; non toglierlo.
- `build/` e `dist/` sono in `.gitignore`.
- Le modifiche solo a `.md`, `scripts/**`, Docker non fanno partire la build (voluto).
- Il `.spec` usa `SPECPATH`, definita da PyInstaller: va lanciato con `pyinstaller`, non con `python`.
