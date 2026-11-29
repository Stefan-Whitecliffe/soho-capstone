# Automated threat-modelled network segmentation and intrusion detection for SOHO environments

IT7745 capstone (Whitecliffe), Stefan Roth-Thomas (20210185).
Academic supervisor: Joseph Dang. Technical supervisor: Darren Jones.

This repository holds the configuration and code for the lab described in the Final Report: a GNS3 lab with a pfSense router and firewall, an Open vSwitch switch with a SPAN mirror, a passive monitoring VM, and an Ansible control node that rebuilds the whole configuration from a clean base.

Status: work in progress. See the commit history for what has actually been built and when. Results are only recorded in `baseline/` and `evidence/` once they have been measured.

## Layout

| Path | Purpose |
|---|---|
| `ansible/` | `site.yml`, inventory, group variables and the roles VlanConfigRole, FirewallRuleRole, SuricataRuleRole and ThreatModelMapping |
| `switch-config/` | Open vSwitch commands and configuration (VLAN ports, trunk, SPAN mirror) |
| `pfsense/` | pfSense settings and rule exports (no passwords or keys) |
| `monitoring/` | Suricata rules (sid 9000001 to 9000004), arpwatch, the beacon analyser and the alert merger |
| `baseline/` | Flat-network baseline measurements (iperf3 and Nping) |
| `evidence/` | Raw command output and logs used in the report |
| `docs/` | Notes, the build commands log and the topology |

## Lab topology (GNS3)

Nodes: pfsense, ovs, wan-sw, nat, ext1, workpc, nas, meta, iot1, kali, guest1, ansible, monitor.
Open vSwitch ports: eth0 trunk to pfSense (VLANs 10, 20, 30, 99); eth1 to eth2 Work; eth3 to eth5 IoT; eth6 Guest; eth7 to eth8 Management (Ansible, monitor mon1); eth9 SPAN mirror output (monitor mon0).
VLANs: 10 Work 10.10.10.0/24, 20 IoT 10.10.20.0/24, 30 Guest 10.10.30.0/24, 99 Management 10.10.99.0/24.

## Security note

No passwords, private keys or tokens are stored here. Do not commit them.
