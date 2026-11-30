#!/usr/bin/env python3
"""Beacon analyser over Suricata EVE flow records (design: Analysis and Design Report, detection layer).

Every RUN_EVERY seconds it looks at the last WINDOW seconds of flows. For each
(source, destination, destination port) with at least MIN_FLOWS flows it measures the gaps
between flow start times. A mean gap of at least MIN_MEAN_GAP seconds with a coefficient of
variation (std/mean) below MAX_CV is regular, machine-like timing, so it writes one line to
/var/log/soho/beacons.log (the alert merger picks it up).

Tune the constants BEFORE the 24 h clean run, never during it (NFR5).
"""
import json, os, statistics, sys, time
from datetime import datetime

EVE = "/var/log/suricata/eve.json"
OUT = "/var/log/soho/beacons.log"
WINDOW = 3600          # seconds of history
RUN_EVERY = 300        # seconds between evaluations
MIN_FLOWS = 10
MIN_MEAN_GAP = 10.0    # seconds
MAX_CV = 0.20
HOME_PREFIX = "10.10."                   # internal addresses (HOME_NET 10.10.0.0/16)
IGNORE_SRC = {"10.10.99.10", "10.10.99.20"}   # Ansible node and monitor: known-good polling
REALERT_AFTER = 3600   # do not repeat an alert for the same key within this many seconds


def parse_ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%f%z").timestamp()


def evaluate(flows, now):
    """flows: {(src, dst, dport): [start_epoch, ...]}. Returns a list of finding dicts."""
    found = []
    for key, starts in flows.items():
        recent = sorted(t for t in starts if now - t <= WINDOW)
        if len(recent) < MIN_FLOWS:
            continue
        gaps = [b - a for a, b in zip(recent, recent[1:])]
        mean = statistics.mean(gaps)
        if mean < MIN_MEAN_GAP:
            continue
        cv = statistics.pstdev(gaps) / mean
        if cv < MAX_CV:
            found.append({"key": key, "flows": len(recent), "mean": mean, "cv": cv})
    return found


def main():
    flows, last_alert = {}, {}
    f, inode, next_run = None, None, time.time() + RUN_EVERY
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    while True:
        try:
            st = os.stat(EVE)
            if f is None or st.st_ino != inode:
                if f:
                    f.close()
                f, inode = open(EVE, "r"), st.st_ino       # read the whole file once at start
        except FileNotFoundError:
            time.sleep(2)
            continue
        line = f.readline()
        if line:
            try:
                e = json.loads(line)
                if e.get("event_type") == "flow":
                    src, dst = e["src_ip"], e["dest_ip"]
                    if (src.startswith(HOME_PREFIX) and not dst.startswith(HOME_PREFIX)
                            and src not in IGNORE_SRC and e.get("proto") in ("TCP", "UDP")):
                        flows.setdefault((src, dst, e.get("dest_port", 0)), []).append(
                            parse_ts(e["flow"]["start"]))
            except (ValueError, KeyError):
                pass
            continue
        time.sleep(0.5)
        now = time.time()
        if now >= next_run:
            next_run = now + RUN_EVERY
            for k in list(flows):                      # drop old flows
                flows[k] = [t for t in flows[k] if now - t <= WINDOW]
                if not flows[k]:
                    del flows[k]
            for r in evaluate(flows, now):
                if now - last_alert.get(r["key"], 0) < REALERT_AFTER:
                    continue
                last_alert[r["key"]] = now
                s, d, p = r["key"]
                with open(OUT, "a") as o:
                    o.write(f"src={s} dst={d} dport={p} flows={r['flows']} "
                            f"mean_gap_s={r['mean']:.1f} cv={r['cv']:.3f} "
                            f"msg=\"Beacon-like periodic connections\"\n")


if __name__ == "__main__":
    main()
