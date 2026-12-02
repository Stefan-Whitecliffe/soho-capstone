#!/bin/sh
# Rebuild the Open vSwitch configuration (idempotent: safe to run again).
# Paste or run on the ovs node after it is (re)created, e.g. after the GNS3 project is closed and reopened.
#   eth0 trunk to pfSense em1 (VLANs 10,20,30,99)     eth1 workpc  VLAN 10      eth2 nas    VLAN 10
#   eth3 meta VLAN 20   eth4 iot1 VLAN 20   eth5 kali VLAN 20   eth6 guest1 VLAN 30
#   eth7 ansible VLAN 99   eth8 monitor ens3 VLAN 99   eth9 monitor ens4 (SPAN capture, untagged output)
# Mirror span0: ingress of the access ports eth1-eth8 copied to eth9 (802.1Q tags are kept).
set -e
ovs-vsctl --may-exist add-br br0
for n in 0 1 2 3 4 5 6 7 8 9; do ovs-vsctl --may-exist add-port br0 eth$n; done

ovs-vsctl set port eth0 vlan_mode=trunk trunks=10,20,30,99
set_tag() { ovs-vsctl set port "$1" tag="$2"; }
set_tag eth1 10; set_tag eth2 10
set_tag eth3 20; set_tag eth4 20; set_tag eth5 20
set_tag eth6 30
set_tag eth7 99; set_tag eth8 99

# recreate the mirror from scratch so a second run does not stack mirrors
ovs-vsctl clear bridge br0 mirrors
ovs-vsctl -- set bridge br0 mirrors=@m \
  -- --id=@p1 get port eth1 -- --id=@p2 get port eth2 -- --id=@p3 get port eth3 -- --id=@p4 get port eth4 \
  -- --id=@p5 get port eth5 -- --id=@p6 get port eth6 -- --id=@p7 get port eth7 -- --id=@p8 get port eth8 \
  -- --id=@p9 get port eth9 \
  -- --id=@m create mirror name=span0 select_src_port=@p1,@p2,@p3,@p4,@p5,@p6,@p7,@p8 output_port=@p9

echo "--- result ---"
ovs-vsctl show
ovs-vsctl list mirror | grep -E "name|output_port|select_src_port"
