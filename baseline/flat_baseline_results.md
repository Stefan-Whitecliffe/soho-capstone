# Flat baseline

Conditions: single untagged network, no VLANs, no firewall rules beyond pfSense defaults, no SPAN mirror.
Path: workpc (10.10.99.100) to ext1 (192.168.42.204) through pfSense, TCP port 443.
Method: iperf3 60 s runs and Nping TCP connect (100 probes) per run, 5 runs.

Commands (ext1): `iperf3 -s -p 443`
Commands (workpc):
```
mkdir -p /root/baseline && cd /root/baseline
for i in 1 2 3 4 5; do iperf3 -c 192.168.42.204 -p 443 -t 60 > iperf_$i.txt; nping --tcp-connect -p 443 -c 100 192.168.42.204 > nping_$i.txt; done
```

| Measure | Result |
|---|---|
| iperf3 receiver rate per run (Mbit/s) | 442, 457, 469, 463, 464 |
| Mean throughput | 459 Mbit/s (sample SD about 10.4) |
| Nping mean of run averages | 2.5602 ms (sample SD 0.29 ms) |
| Per-run Nping averages | 2.363, 2.351, 2.369, 2.731, 2.987 ms |

Pass lines for the segmented network: throughput at least 413 Mbit/s (NFR1); mean latency at most about 12.6 ms (NFR2).
