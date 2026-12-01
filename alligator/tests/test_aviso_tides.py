"""Tests for alligator.aviso_tides (design: alligator/design/aviso_tides.md).

No test reaches AVISO: an autouse fixture makes the real _curl fail, the `server` fixture replaces
it with a fake server holding small FES-like files built here, and the one test of _curl itself
replaces subprocess.run, so curl never runs.
"""

import hashlib
import io
import lzma
import os
import subprocess
import sys
import tarfile
from pathlib import Path

import netCDF4
import numpy as np
import pytest

from alligator import aviso_tides as at
from alligator.cli import aviso_tides as cli

USER, PASSWORD = "someone", 's3cret pa55"word'
GULF = (-156.0, -144.0, 54.0, 61.7)
LON = np.arange(0.0, 360.0, 0.5)  # FES convention, 0-360
LAT = np.arange(-80.0, 80.5, 0.5)
FILL = 1.0e10


REAL_CURL = at._curl  # for the one test of _curl itself, with subprocess.run faked


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Any test that would reach the real AVISO server fails instead."""

    def refuse(remote, *args, **kwargs):
        raise AssertionError(f"test tried to reach AVISO for {remote}")

    monkeypatch.setattr(at, "_curl", refuse)


def nc_bytes(tmp_path, names, seed):
    """A FES-like file: lon/lat axes, two (lat, lon) variables with attributes, fill north of 70N."""
    path = tmp_path / f"src_{seed}.nc"
    rng = np.random.default_rng(seed)
    with netCDF4.Dataset(path, "w") as ds:
        ds.title = f"fake FES {seed}"
        ds.createDimension("lat", len(LAT))
        ds.createDimension("lon", len(LON))
        ds.createVariable("lat", "f8", ("lat",))[:] = LAT
        lon = ds.createVariable("lon", "f8", ("lon",))
        lon[:] = LON
        lon.valid_min, lon.valid_max = 0.0, 359.5  # as in FES2022b
        ds.createDimension("nv", 2)
        bnds = ds.createVariable("lon_bnds", "f4", ("lon", "nv"))
        bnds[:] = np.stack([LON - 0.25, LON + 0.25], axis=1)
        for name in names:
            var = ds.createVariable(name, "f4", ("lat", "lon"), fill_value=FILL)
            var.units = "cm" if name in ("amplitude", "Ua", "Va") else "degrees"
            data = rng.uniform(0, 100, (len(LAT), len(LON))).astype("f4")
            data[LAT > 70, :] = FILL
            var[:] = data
    data = path.read_bytes()
    path.unlink()
    return data


def tar_xz(folder, members):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:xz") as tar:
        info = tarfile.TarInfo(folder)
        info.type = tarfile.DIRTYPE
        tar.addfile(info)
        for name, data in members.items():
            info = tarfile.TarInfo(f"{folder}/{name}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


HEIGHT_WAVES = (
    "j1",
    "k1",
    "m2",
    "o1",
    "q1",
    "lambda2",
)  # q1 has heights but no currents
CURRENT_WAVES = (
    "j1",
    "k1",
    "m2",
    "o1",
    "la2",
)  # la2 = lambda2, as the FES2014 readme names it


@pytest.fixture(scope="module")
def server_files(tmp_path_factory):
    """Remote path -> bytes. Built once per module: compressing the fake files is the slow part."""
    tmp = tmp_path_factory.mktemp("server")
    files, seed = {}, 0
    for wave in HEIGHT_WAVES:
        seed += 1
        files[f"{at.HEIGHTS_DIR}/{wave}_fes2022.nc.xz"] = lzma.compress(
            nc_bytes(tmp, ("amplitude", "phase"), seed)
        )
    for kind, rel in at.TARBALLS.items():
        folder = rel.rsplit("/", 1)[1].removesuffix(".tar.xz")
        names = ("Ua", "Ug") if kind == "u" else ("Va", "Vg")
        members = {}
        for wave in CURRENT_WAVES:
            seed += 1
            members[f"{wave}.nc"] = nc_bytes(tmp, names, seed)
        files[rel] = tar_xz(folder, members)
        sha = hashlib.sha256(files[rel]).hexdigest()
        files[rel + ".sha256sum"] = f"{sha}  {folder}.tar.xz\n".encode()
    return files


@pytest.fixture
def server(server_files, monkeypatch):
    """A fake server (per test, so a test may change its files) installed as _curl, plus a call log."""
    files = dict(server_files)
    calls = []

    def fake_curl(remote, creds, dest=None, head=False):
        assert creds == (USER, PASSWORD)
        if remote not in files:
            raise RuntimeError(f"curl failed on {remote}, exit 22: 404")
        data = files[remote]
        if head:
            calls.append(("head", remote))
            return f"HTTP/1.1 200 \r\nContent-Length: {len(data)}\r\n\r\n".encode()
        if dest is None:
            calls.append(("read", remote))
            return data
        offset = dest.stat().st_size if dest.exists() else 0  # curl -C -
        calls.append(("get", remote, offset))
        with open(dest, "ab") as f:
            f.write(data[offset:])
        return b""

    monkeypatch.setattr(at, "_curl", fake_curl)
    return {"files": files, "calls": calls}


@pytest.fixture
def repo(tmp_path):
    """A git repository with .secrets/ ignored and an AVISO secrets file in it."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_text(".secrets/\n")
    (tmp_path / ".secrets").mkdir()
    secrets = tmp_path / ".secrets" / "aviso.env"
    secrets.write_text(f"{at.USER_KEY}={USER}\n{at.PASSWORD_KEY}='{PASSWORD}'\n")
    return tmp_path


def run(repo, out="tides", waves=("M2", "K1"), **kw):
    kw.setdefault("box", GULF)
    return at.fetch(
        repo / out,
        waves,
        secrets=repo / ".secrets" / "aviso.env",
        cache=repo / "cache",
        **kw,
    )


def read(path, name):
    with netCDF4.Dataset(path) as ds:
        ds.set_auto_mask(False)
        return (
            ds["lon"][:],
            ds["lat"][:],
            ds[name][:],
            dict(ds[name].__dict__),
            ds.title,
        )


# --- Behaviour step 1: arguments, before any network -----------------------


@pytest.mark.parametrize(
    ("kw", "match"),
    [
        ({"waves": ("M2", "X9")}, "unknown wave"),
        ({"box": (-5.0, 5.0, 50.0, 60.0)}, "seam"),
        ({"box": None}, "exactly one"),
        ({"grid": "g.nc"}, "exactly one"),
        ({"box": (-156.0, -144.0, 62.0, 54.0)}, "north"),
    ],
)
def test_refuses_bad_arguments_offline(repo, server, kw, match):
    with pytest.raises(ValueError, match=match):
        run(repo, **kw)
    assert server["calls"] == []
    assert not (repo / "tides").exists()


def test_refuses_existing_out(repo, server):
    (repo / "tides").mkdir()
    with pytest.raises(FileExistsError):
        run(repo)
    assert server["calls"] == []


# --- step 2: secrets -------------------------------------------------------------


def test_refuses_missing_secrets(repo, server):
    (repo / ".secrets" / "aviso.env").unlink()
    with pytest.raises(FileNotFoundError, match=at.USER_KEY):
        run(repo)
    assert server["calls"] == []


def test_refuses_secrets_not_ignored(repo, server):
    (repo / ".gitignore").write_text("")
    with pytest.raises(RuntimeError, match="not ignored by git"):
        run(repo)
    assert server["calls"] == []


def test_refuses_missing_key(repo, server):
    (repo / ".secrets" / "aviso.env").write_text(f"{at.USER_KEY}={USER}\n")
    with pytest.raises(ValueError, match=at.PASSWORD_KEY):
        run(repo)


# --- steps 3-5: download, extract, crop -------------------------------------------


def test_writes_cropped_files(repo, server):
    files = run(repo)
    assert set(files) == {"M2", "K1"}
    out = repo / "tides"
    assert sorted(p.name for p in out.iterdir()) == [
        "SOURCES.md", "fes2014a_u", "fes2014a_v", "fes2022b_h",
    ]  # fmt: skip
    assert files["M2"] == {
        "h": out / "fes2022b_h" / "m2.nc",
        "u": out / "fes2014a_u" / "m2.nc",
        "v": out / "fes2014a_v" / "m2.nc",
    }
    lon, lat, amp, attrs, title = read(files["M2"]["h"], "amplitude")
    # Box + 1 degree margin, in 0-360: lon 203-217, lat 53-62.7; the 0.5 degree grid points inside.
    # In the box's convention (GULF is -180-180): 203-217 E written as -157 to -143.
    assert lon[0] == -157.0 and lon[-1] == -143.0
    assert lat[0] == 53.0 and lat[-1] == 62.5
    assert attrs["units"] == "cm" and attrs["_FillValue"] == pytest.approx(FILL)
    assert title.startswith("fake FES")
    # Values are the source's, unchanged.
    src = repo / "src.nc"
    src.write_bytes(
        lzma.decompress(server["files"][f"{at.HEIGHTS_DIR}/m2_fes2022.nc.xz"])
    )
    _, _, full, _, _ = read(src, "amplitude")
    i0, j0 = int(np.argmax(LON == 203.0)), int(np.argmax(LAT == 53.0))  # -157 E
    np.testing.assert_array_equal(amp, full[j0 : j0 + len(lat), i0 : i0 + len(lon)])
    _, _, ug, _, _ = read(files["K1"]["u"], "Ug")
    assert ug.shape == amp.shape
    assert "m2_fes2022.nc.xz" in (out / "SOURCES.md").read_text()


def test_out_has_normal_permissions(repo, server):
    old = os.umask(0o022)
    try:
        run(repo)
    finally:
        os.umask(old)
    assert oct((repo / "tides").stat().st_mode & 0o777) == "0o755"


def test_lon_written_in_box_convention(repo, server):
    """pytools wraps longitudes only for global data, so lon must match the grid's convention."""
    a = run(repo, "a", box=GULF)
    b = run(repo, "b", box=(204.0, 216.0, 54.0, 61.7))
    with netCDF4.Dataset(a["M2"]["h"]) as ds:
        assert ds["lon"][0] == -157.0 and ds["lon"][-1] == -143.0
        assert (ds["lon"].valid_min, ds["lon"].valid_max) == (-180.0, 180.0)
        assert list(ds["lon_bnds"][0]) == [-157.25, -156.75]
    with netCDF4.Dataset(b["M2"]["u"]) as ds:
        assert ds["lon"][0] == 203.0 and ds["lon"][-1] == 217.0
        assert (ds["lon"].valid_min, ds["lon"].valid_max) == (0.0, 360.0)


def test_refuses_negative_box_across_180(repo, server):
    with pytest.raises(ValueError, match="crosses 180"):
        run(repo, box=(-190.0, -170.0, 50.0, 60.0))
    assert not (repo / "tides").exists()


def test_box_conventions_agree(repo, server):
    a = run(repo, "a", box=GULF)
    b = run(repo, "b", box=(204.0, 216.0, 54.0, 61.7))
    for kind in ("h", "u"):
        name = "amplitude" if kind == "h" else "Ua"
        np.testing.assert_array_equal(
            read(a["M2"][kind], name)[2], read(b["M2"][kind], name)[2]
        )


def test_box_from_grid(repo, server):
    grid = repo / "grd.nc"
    with netCDF4.Dataset(grid, "w") as ds:
        ds.createDimension("eta_rho", 3)
        ds.createDimension("xi_rho", 4)
        lon, lat = np.meshgrid(np.linspace(-156, -144, 4), np.linspace(54, 61.7, 3))
        ds.createVariable("lon_rho", "f8", ("eta_rho", "xi_rho"))[:] = lon
        ds.createVariable("lat_rho", "f8", ("eta_rho", "xi_rho"))[:] = lat
    a = run(repo, "a", box=None, grid=grid)
    b = run(repo, "b", box=GULF)
    np.testing.assert_array_equal(
        read(a["K1"]["h"], "phase")[2], read(b["K1"]["h"], "phase")[2]
    )


def test_alias_lambda2_found_as_la2(repo, server):
    files = run(repo, waves=("Lambda2",))
    assert files["LAMBDA2"]["u"].name == "lambda2.nc"
    assert files["LAMBDA2"]["u"].is_file()


def test_cache_reused(repo, server):
    run(repo, "a")
    server["calls"].clear()
    run(repo, "b")
    assert server["calls"] == []


def test_more_waves_download_only_new_heights(repo, server):
    run(repo, "a", waves=("M2",))
    server["calls"].clear()
    run(repo, "b", waves=("M2", "O1"))
    downloads = [c for c in server["calls"] if c[0] == "get"]
    assert downloads == [("get", f"{at.HEIGHTS_DIR}/o1_fes2022.nc.xz", 0)]


def test_resumes_partial_download(repo, server):
    rel = f"{at.HEIGHTS_DIR}/m2_fes2022.nc.xz"
    part = repo / "cache" / (rel + ".part")
    part.parent.mkdir(parents=True)
    half = len(server["files"][rel]) // 2
    part.write_bytes(server["files"][rel][:half])
    run(repo)
    assert ("get", rel, half) in server["calls"]
    assert (repo / "cache" / rel).read_bytes() == server["files"][rel]


def test_complete_part_is_not_downloaded_again(repo, server):
    rel = f"{at.HEIGHTS_DIR}/m2_fes2022.nc.xz"
    part = repo / "cache" / (rel + ".part")
    part.parent.mkdir(parents=True)
    part.write_bytes(server["files"][rel])
    run(repo)
    assert not [c for c in server["calls"] if c[0] == "get" and c[1] == rel]
    assert (repo / "cache" / rel).is_file()


def test_wrong_checksum_leaves_nothing(repo, server):
    rel = at.TARBALLS["v"]
    server["files"][rel + ".sha256sum"] = b"0" * 64 + b"  northward_velocity.tar.xz\n"
    with pytest.raises(RuntimeError, match="sha256"):
        run(repo)
    assert not (repo / "tides").exists()
    assert not (repo / "cache" / rel).exists()
    assert not (repo / "cache" / (rel + ".part")).exists()
    assert [p.name for p in repo.iterdir() if p.name.startswith(".tides")] == []


def test_wrong_size_leaves_nothing(repo, server, monkeypatch):
    """The server advertises more bytes than arrive (a cut-off transfer)."""
    real = at._size
    rel = f"{at.HEIGHTS_DIR}/m2_fes2022.nc.xz"
    monkeypatch.setattr(at, "_size", lambda r, c: real(r, c) + (10 if r == rel else 0))
    with pytest.raises(RuntimeError, match="bytes"):
        run(repo)
    assert not (repo / "cache" / rel).exists()
    assert not (repo / "cache" / (rel + ".part")).exists()
    assert not (repo / "tides").exists()


def test_missing_member(repo, server):
    with pytest.raises(RuntimeError, match="no member for q1"):
        run(repo, waves=("M2", "Q1"))
    assert not (repo / "tides").exists()
    assert [p.name for p in repo.iterdir() if p.name.startswith(".tides")] == []


def test_box_without_data(repo, server):
    with pytest.raises(ValueError, match="no valid value"):
        run(repo, box=(-156.0, -144.0, 72.0, 75.0))
    assert not (repo / "tides").exists()


# --- step 6 and the transport: secrets never leak ---------------------------------


def test_curl_keeps_password_out_of_argv_and_errors(monkeypatch):
    seen = {}

    def fake_run(cmd, capture_output, check):
        netrc = cmd[cmd.index("--netrc-file") + 1]
        seen.update(
            cmd=cmd,
            netrc=Path(netrc).read_text(),
            mode=oct(os.stat(netrc).st_mode & 0o777),
        )
        stderr = f"curl: (22) 401 for {USER}:{PASSWORD} in {netrc}".encode()
        return subprocess.CompletedProcess(cmd, 22, b"", stderr)

    monkeypatch.setattr(at.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError) as err:
        REAL_CURL("x/y.nc", (USER, PASSWORD))
    assert all(PASSWORD not in arg and USER not in arg for arg in seen["cmd"])
    assert "-k" not in seen["cmd"] and "--insecure" not in seen["cmd"]
    assert "--fail" in seen["cmd"]
    assert f"{at.BASE_URL}/x/y.nc" in seen["cmd"]
    assert at.BASE_URL.startswith("https://")
    assert seen["mode"] == "0o600"
    assert (
        seen["netrc"]
        == f'machine {at.HOST} login {USER} password "s3cret pa55\\"word"\n'
    )
    assert PASSWORD not in str(err.value) and "login refused" in str(err.value)
    assert not os.path.exists(seen["cmd"][seen["cmd"].index("--netrc-file") + 1])


def test_size_from_content_length(monkeypatch):
    headers = (
        b"HTTP/1.1 200 \r\nAccept-Ranges: bytes\r\nContent-Length: 2210806936\r\n\r\n"
    )
    monkeypatch.setattr(at, "_curl", lambda r, c, head=False: headers if head else b"")
    assert at._size("x", (USER, PASSWORD)) == 2210806936  # AVISO's HEAD, 2026-12-01


# --- CLI ---------------------------------------------------------------------------


def test_cli_prints_tides_ini(repo, server, monkeypatch, capsys):
    out = repo / "tides"
    monkeypatch.setattr(
        sys,
        "argv",
        ["croco-aviso-tides", str(out), "--box", *map(str, GULF), "--waves", "m2,k1",
         "--secrets", str(repo / ".secrets" / "aviso.env"), "--cache", str(repo / "cache")],
    )  # fmt: skip
    assert cli.main() == 0
    printed = capsys.readouterr().out
    assert f"tide_dir = {out.resolve()}/" in printed
    assert "tide_multi_files_elev_file = fes2022b_h/<tide_wave>.nc" in printed
    assert "tide_multi_files_v_file = fes2014a_v/<tide_wave>.nc" in printed
    assert PASSWORD not in printed


def test_cli_error_exit_1(monkeypatch, capsys):
    """In-process, so the no_network guard covers it too."""
    monkeypatch.setattr(
        sys,
        "argv",
        ["croco-aviso-tides", "/nonexistent/x", "--box", "-5", "5", "50", "60"],
    )
    assert cli.main() == 1
    assert "seam" in capsys.readouterr().err
