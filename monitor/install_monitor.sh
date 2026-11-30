#!/bin/bash
# Run on the monitor node from the repo copy:  sudo bash install_monitor.sh
set -e
cd "$(dirname "$0")"
install -d /etc/suricata/soho /var/log/soho
install -m 644 local.rules threshold.config /etc/suricata/soho/
install -m 755 mon0-setup.sh /usr/local/sbin/mon0-setup.sh
install -m 644 mon0-setup.service soho-suricata.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now mon0-setup.service
echo "--- config test ---"
suricata -T -c /etc/suricata/suricata.yaml -k none -S /etc/suricata/soho/local.rules \
  --set "vars.address-groups.HOME_NET=[10.10.0.0/16]" --set threshold-file=/etc/suricata/soho/threshold.config \
  && echo CONFIG_OK
systemctl enable --now soho-suricata.service
sleep 5
systemctl is-active soho-suricata.service
ip -br link | grep mon0
