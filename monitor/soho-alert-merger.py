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
    """Yield new lines from a file, surviving rotation and a file that does not exist yet.

    A file that already exists when we start is read from its end (only new lines).
    A file that appears later, or is replaced, is read from its start so nothing is missed.
    """
    f, inode = None, None
    existed = os.path.exists(path)
    while True:
        try:
            st = os.stat(path)
            if f is None or st.st_ino != inode:
                if f:
                    f.close()
                f = open(path, "r")
                inode = st.st_ino
                if existed:
                    f.seek(0, os.SEEK_END)
                existed = False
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


def parse_arpwatch(lines):
    """Turn arpwatch debug reports into (severity, text) tuples.

    A report looks like:
      Subject: new station (host) mon0.20       <- event keyword first, interface last
      ip address: 10.10.20.100
      ethernet address: 0:c:..
      old ethernet address: 0:c:..              <- only for changes
      timestamp: ...                             <- last field we need, emit here
    """
    pending = None
    for line in lines:
        line = line.rstrip("\n")
        m = re.search(r"Subject:\s*(" + "|".join(ARP_EVENTS) + r")\b.*?(\S+)\s*$", line)
        if m:
            pending = {"event": m.group(1), "iface": m.group(2)}
            continue
        if pending is None:
            continue
        for key, pat in (("ip", r"^\s*ip address:\s*(\S+)"),
                         ("mac", r"^\s*ethernet address:\s*(\S+)"),
                         ("old", r"^\s*old ethernet address:\s*(\S+)")):
            mm = re.search(pat, line)
            if mm:
                pending[key] = mm.group(1)
        if re.search(r"^\s*timestamp:", line):
            alert = pending["event"] in ("changed ethernet address", "flip flop",
                                         "ethernet mismatch", "reused old ethernet address")
            text = (f"event=\"{pending['event']}\" iface={pending['iface']} ip={pending.get('ip', '-')} "
                    f"mac={pending.get('mac', '-')}")
            if "old" in pending:
                text += f" old_mac={pending['old']}"
            yield ("sev1" if alert else "sev3", text)
            pending = None


def watch_arpwatch():
    cmd = ["journalctl", "-f", "-n", "0", "-o", "cat", "-u", "soho-arpwatch@*"]
    while True:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True, bufsize=1)
        for sev, text in parse_arpwatch(p.stdout):
            emit("arpwatch", sev, text)
        time.sleep(3)


if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    emit("merger", "info", "started")
    for fn in (watch_suricata, watch_beacons, watch_arpwatch):
        threading.Thread(target=fn, daemon=True).start()
    while True:
        time.sleep(60)
