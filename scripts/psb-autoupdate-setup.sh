#!/bin/sh
# Da lanciare UNA VOLTA nel container: dopo, ogni push su GitHub arriva da solo sul sito (entro ~2 minuti).
# Dall'host Proxmox:
#   pct exec 104 -- sh -c "curl -fsSL https://raw.githubusercontent.com/locohub-it/povero-senza-biga/main/scripts/psb-autoupdate-setup.sh | sh"
set -e

cat >/usr/local/bin/psb-autoupdate <<'INNER'
#!/bin/sh
# Se su GitHub c'e' una versione nuova, aggiorna il sito (psb-update); altrimenti non fa nulla.
cd /opt/psb/app
runuser -u psb -- git fetch -q origin
[ "$(runuser -u psb -- git rev-parse HEAD)" = "$(runuser -u psb -- git rev-parse '@{u}')" ] && exit 0
exec /usr/local/bin/psb-update
INNER
chmod 755 /usr/local/bin/psb-autoupdate

cat >/etc/systemd/system/psb-autoupdate.service <<'INNER'
[Unit]
Description=Povero senza biga: aggiorna da GitHub se c'e' una versione nuova

[Service]
Type=oneshot
ExecStart=/usr/local/bin/psb-autoupdate
INNER

cat >/etc/systemd/system/psb-autoupdate.timer <<'INNER'
[Unit]
Description=Controlla ogni 2 minuti se c'e' una versione nuova

[Timer]
OnBootSec=2min
OnUnitActiveSec=2min

[Install]
WantedBy=timers.target
INNER

systemctl daemon-reload
systemctl enable --now psb-autoupdate.timer
/usr/local/bin/psb-autoupdate
echo "aggiornamento automatico attivo: ogni push su GitHub arriva sul sito entro ~2 minuti"
