#!/bin/bash
# Second installer: arpwatch per VLAN + alert merger.  Run on monitor:  sudo bash install_detection.sh
# Optional: GW_MAC=aa:bb:cc:dd:ee:ff sudo -E bash install_detection.sh   (seeds the gateway MAC binding)
set -e
cd "$(dirname "$0")"
install -d /var/lib/arpwatch /var/log/soho
install -m 755 soho-alert-merger.py soho-beacon-analyser.py /usr/local/sbin/
install -m 644 soho-arpwatch@.service soho-alert-merger.service soho-beacon-analyser.service /etc/systemd/system/
if [ -n "$GW_MAC" ]; then
  for pair in "10 mon0.10" "20 mon0.20" "30 mon0.30" "99 mon0.99"; do
    set -- $pair
    printf '%s\t10.10.%s.1\t%s\t\n' "$GW_MAC" "$1" "$(date +%s)" > /var/lib/arpwatch/$2.dat
  done
fi
systemctl daemon-reload
for i in mon0.10 mon0.20 mon0.30 mon0.99; do touch /var/lib/arpwatch/$i.dat; systemctl enable soho-arpwatch@$i.service; systemctl restart soho-arpwatch@$i.service; done
systemctl enable soho-alert-merger.service soho-beacon-analyser.service
systemctl restart soho-alert-merger.service soho-beacon-analyser.service
sleep 3
systemctl is-active soho-arpwatch@mon0.10 soho-arpwatch@mon0.20 soho-arpwatch@mon0.30 soho-arpwatch@mon0.99 soho-alert-merger soho-beacon-analyser
tail -3 /var/log/soho/alerts.log
