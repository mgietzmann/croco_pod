"""Make the 04a (3-day river test) and 04b (month) run folders of a sim from its 03a, as was done by hand
for sims/peninsula_2km_sep (04a_rivers, 04b_month):

- 04a: 03a's cppdefs.h, param.h, patched get_vbc.F / bulk_flux.F, jobcomp, croco.in; PSOURCE and
  PSOURCE_NCFILE defined; Msrc 300; grid, initial and psource block from the croco-rivers output folder.
- 04b: 04a's files and binary; end date = the month's last hour, DT_RST 24, U and V in history.

Usage: python make_04.py SIM_DIR SOURCES_NAME MONTH_END   (e.g. yakutat_2km_apr sources_2021-04 "2021-04-30 23:00:00")
Then compile 04a (./jobcomp) and copy its croco binary into 04b.
"""

import re
import shutil
import sys
from pathlib import Path

sim, sources, month_end = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3]
src = sim / "03_atmosphere" / "03a_atmosphere"
riv = sim / "04_rivers"
a, b = riv / "04a_rivers", riv / "04b_month"
for d in (a, b):
    d.mkdir()
FILES = ("cppdefs.h", "param.h", "get_vbc.F", "bulk_flux.F", "jobcomp", "croco.in")
GITIGNORE = Path(__file__).resolve().parent / "peninsula_2km_sep/04_rivers/04a_rivers/.gitignore"
for f in FILES:
    shutil.copy2(src / f, a / f)
shutil.copy2(GITIGNORE, a / ".gitignore")
n_src = sum(1 for _ in open(riv / sources / "sources.csv")) - 1


def edit(path: Path, rep):
    s = path.read_text()
    for old, new in rep:
        if s.count(old) != 1:
            raise SystemExit(f"{path}: {old!r} found {s.count(old)} times")
        s = s.replace(old, new)
    path.write_text(s)


c = (a / "cppdefs.h").read_text()
for key, text in [("PSOURCE ", f"# define PSOURCE         /* 04a: rivers on, {n_src} GloFAS/USGS sources (stock) */"),
                  ("PSOURCE_NCFILE", "# define PSOURCE_NCFILE  /* 04a: daily discharge, T, S from croco_runoff.nc (stock) */")]:
    pat = re.compile(r"^# undef  " + re.escape(key) + r".*$", re.M)
    if len(pat.findall(c)) != 1:
        raise SystemExit(f"cppdefs: {key}")
    c = pat.sub(text, c)
(a / "cppdefs.h").write_text(c)
edit(a / "param.h", [("      parameter (Msrc=30)        ! ====== == ===== =======",
                      f"      parameter (Msrc=300)       ! 04a: {n_src} river sources (stock: 30)")])

s = (a / "croco.in").read_text()
title = s.splitlines()[1]
new_title = re.sub(r" 03a: ", " 04a: ", title).replace("(no rivers; wet reference for croco-rivers)",
                                                     f"rivers (GloFAS/USGS, {sources}), 3-day test")
s = s.replace(title, new_title, 1)
s = s.replace("                 ../croco_grd.nc", f"                 ../{sources}/croco_grd_rivers.nc", 1)
s = re.sub(r"                 \.\./(hrrr_ak_bulk|era5_bulk)", r"                 ../../03_atmosphere/\1", s, count=1)
s = re.sub(r"                 \.\./\.\./02_currents/croco_ini_mercator_Y\d+M\d+\.nc",
           f"                 ../{sources}/croco_ini_rivers.nc", s, count=1)
i = s.index("psource_ncfile:")
j = s.index("\n", s.index("Vilaine_arzal", i)) + 1
ps = (riv / sources / "croco_in_psource.txt").read_text().replace(
    "                  croco_runoff.nc", f"                  ../{sources}/croco_runoff.nc", 1)
if f"../{sources}/croco_runoff.nc" not in ps:
    raise SystemExit("psource block: runoff file line not found")
s = s[:i] + ps + ("" if ps.endswith("\n") else "\n") + s[j:]
for must in (f"../{sources}/croco_grd_rivers.nc", f"../{sources}/croco_ini_rivers.nc", "../../03_atmosphere/"):
    if must not in s:
        raise SystemExit(f"croco.in: {must} missing")
(a / "croco.in").write_text(s)

for f in FILES:
    shutil.copy2(a / f, b / f)
shutil.copy2(GITIGNORE, b / ".gitignore")
s = (b / "croco.in").read_text()
lines = s.splitlines()
lines[1] = lines[1].replace(" 04a: ", " 04b: ").replace(", 3-day test", f", the month (to {month_end[:16]}), hourly 3D u, v")
s = "\n".join(lines) + "\n"
s = re.sub(r"(end_date: \n)\S+ \S+", r"\g<1>" + month_end, s, count=1)
edit_pairs = [("                   1.0       24           240 ", "                   1.0       24           24 "),
              ("                          T    T   T   F  F    30*F", "                          T    T   T   T  T    30*F")]
for old, new in edit_pairs:
    if s.count(old) != 1:
        raise SystemExit(f"04b croco.in: {old!r}")
    s = s.replace(old, new)
(b / "croco.in").write_text(s)
print(f"made {a} and {b} ({n_src} sources)")
