#!/bin/sh
# Capture NIC (ens4 = mon0) and per-VLAN sub-interfaces. Run at boot by mon0-setup.service.
ip link set ens4 up promisc on
ethtool -K ens4 gro off lro off tso off gso off 2>/dev/null || true
for v in 10 20 30 99; do
  ip link show mon0.$v >/dev/null 2>&1 || ip link add link ens4 name mon0.$v type vlan id $v
  ip link set mon0.$v up promisc on
done
