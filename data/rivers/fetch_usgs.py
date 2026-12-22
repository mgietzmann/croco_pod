"""Fetch USGS NWIS daily values for every gauge in a box that has data in a period.

Writes into <out_dir>/raw/usgs/:
  sites_in_box.txt                  parameter code, site, name, lat, lon (gauges with daily values in the period)
  site_info.rdb                     expanded site records (drain_area_va, sq mi) for those gauges
  dv_00060_<start>_<end>.json       daily discharge (cfs), as croco-rivers reads it
  dv_00010_<start>_<end>.json       daily water temperature (C)

The NWIS site service limits a bounding box to 25 square degrees, so larger boxes are split.

Usage: python fetch_usgs.py OUT_DIR WEST SOUTH EAST NORTH START END
  e.g. python fetch_usgs.py yakutat -147.0 56.5 -135.5 60.5 2021-03-25 2021-05-08
"""

import csv
import io
import math
import sys
import time
import urllib.request
from pathlib import Path

SITE = "https://waterservices.usgs.gov/nwis/site/"
DV = "https://waterservices.usgs.gov/nwis/dv/"
PARAMS = ("00060", "00010")


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "croco-model-setup"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:  # NWIS: no sites match
                return b""
            if attempt == 2:
                raise
        except urllib.error.URLError:
            if attempt == 2:
                raise
        time.sleep(5)
    return b""


def rdb_rows(text: str) -> list[dict]:
    lines = [l for l in text.splitlines() if l and not l.startswith("#")]
    if len(lines) < 2:
        return []
    rows = list(csv.DictReader(io.StringIO("\n".join(lines)), delimiter="\t"))
    return rows[1:]  # second line is the column-format row


def boxes(w: float, s: float, e: float, n: float) -> list[tuple]:
    """Split the box into parts of at most 25 square degrees (NWIS bBox limit)."""
    nx = math.ceil((e - w) * (n - s) / 24.0)
    step = (e - w) / nx
    return [(round(w + k * step, 4), s, round(w + (k + 1) * step, 4), n) for k in range(nx)]


def main() -> None:
    out, w, s, e, n, start, end = sys.argv[1:8]
    w, s, e, n = map(float, (w, s, e, n))
    raw = Path(out) / "raw" / "usgs"
    raw.mkdir(parents=True, exist_ok=True)
    found = {}  # (param, site) -> row
    for p in PARAMS:
        for b in boxes(w, s, e, n):
            url = (f"{SITE}?format=rdb&bBox={b[0]},{b[1]},{b[2]},{b[3]}&hasDataTypeCd=dv&parameterCd={p}"
                   f"&startDT={start}&endDT={end}&siteStatus=all")
            for r in rdb_rows(get(url).decode()):
                found[(p, r["site_no"])] = r
    lines = [f"{p} {site} {r['station_nm']} {r['dec_lat_va']} {r['dec_long_va']}"
             for (p, site), r in sorted(found.items())]
    (raw / "sites_in_box.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines) if lines else "no gauges with daily values in the period")
    sites = sorted({site for _, site in found})
    if not sites:
        return
    info = get(f"{SITE}?format=rdb&sites={','.join(sites)}&siteOutput=expanded")
    (raw / "site_info.rdb").write_bytes(info)
    for p in PARAMS:
        with_p = sorted(site for q, site in found if q == p)
        if not with_p:
            continue
        data = get(f"{DV}?format=json&sites={','.join(with_p)}&parameterCd={p}&startDT={start}&endDT={end}")
        (raw / f"dv_{p}_{start}_{end}.json").write_bytes(data)
        print(f"wrote dv_{p}_{start}_{end}.json ({len(with_p)} sites)")


if __name__ == "__main__":
    main()
