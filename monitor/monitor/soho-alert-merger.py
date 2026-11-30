#!/usr/bin/env python3
"""Merge Suricata alerts, arpwatch reports and beacon-analyser findings into one log.

Output: /var/log/soho/alerts.log, one line per alert:
  <UTC time> <source> <severity> key=value ... msg="..."
"""
import json, os, re, subprocess, sys, threading, time
from datetime import datetime, timezone

OUT = "/var/log/soho/alerts.log"
EVE = "/var/log/suricata/eve.json"
BEACONS = "/var/log/soho/beacons.log"
lock = threading.Lock()

ARP_EVENTS = ("new station", "changed ethernet address", "flip flop",
              "reused old ethernet address", "ethernet mismatch", "bogon")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def emit(source, severity, text):
    line = f"{now()} {source} {severity} {text}\n"
    with lock:
        with open(OUT, "a") as f:
            f.write(line)


def follow(path):
    """Yield new lines from a file, surviving rotation and a file that does not exist yet."""
    f, inode = None, None
    while True:
        try:
            st = os.stat(path)
            if f is None or st.st_ino != inode:
                if f:
                    f.close()
                f = open(path, "r")
                inode = st.st_ino
                f.seek(0, os.SEEK_END)
        except FileNotFoundError:
            time.sleep(2)
            continue
        line = f.readline()
        if line:
            yield line
        else:
            time.sleep(0.5)


def watch_suricata():
    for line in follow(EVE):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("event_type") != "alert":
            continue
        a = e["alert"]
        emit("suricata", f"sev{a.get('severity', 3)}",
             f"sid={a.get('signature_id')} src={e.get('src_ip')} dst={e.get('dest_ip')} "
             f"proto={e.get('proto')} dport={e.get('dest_port', '-')} msg=\"{a.get('signature')}\"")


def watch_beacons():
    for line in follow(BEACONS):
        line = line.strip()
        if line:
            emit("beacon", "sev2", line)


def watch_arpwatch():
    cmd = ["journalctl", "-f", "-n", "0", "-o", "cat", "-u", "soho-arpwatch@*"]
    while True:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True, bufsize=1)
        pending = None
        for line in p.stdout:
            line = line.rstrip("\n")
            m = re.search(r"Subject:\s*(.+?)(?:\s*\((\S+)\))?\s*$", line)
            if m and any(k in m.group(1) for k in ARP_EVENTS):
                pending = {"event": m.group(1).strip(), "ip": m.group(2) or "-"}
                continue
            if pending is not None:
                m2 = re.search(r"^\s*ethernet address:\s*(\S+)", line)
                m3 = re.search(r"^\s*old ethernet address:\s*(\S+)", line)
                if m2:
                    pending["mac"] = m2.group(1)
                if m3:
                    pending["old"] = m3.group(1)
                    sev = "sev1" if "changed" in pending["event"] or "flip" in pending["event"] else "sev3"
                    emit("arpwatch", sev, f"event=\"{pending['event']}\" ip={pending['ip']} "
                         f"mac={pending.get('mac', '-')} old_mac={pending['old']}")
                    pending = None
                elif "timestamp" in line:
                    sev = "sev3" if "new station" in pending["event"] else "sev1"
                    emit("arpwatch", sev, f"event=\"{pending['event']}\" ip={pending['ip']} "
                         f"mac={pending.get('mac', '-')}")
                    pending = None
        time.sleep(3)


if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    emit("merger", "info", "started")
    for fn in (watch_suricata, watch_beacons, watch_arpwatch):
        threading.Thread(target=fn, daemon=True).start()
    while True:
        time.sleep(60)
