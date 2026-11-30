"""Tests for alligator.copernicus_login (design: alligator/design/copernicus_login.md).

No network: copernicusmarine.login is replaced by a fake.
"""

import subprocess
import sys

import copernicusmarine
import pytest

from alligator import copernicus_login as cl
from alligator.cli import copernicus_login as cli

USER, PASSWORD = "someone", "s3cret-pa55"


@pytest.fixture
def repo(tmp_path):
    """A git repository with .secrets/ ignored."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_text(".secrets/\n")
    (tmp_path / ".secrets").mkdir()
    return tmp_path


def write_secrets(path, user=USER, password=PASSWORD):
    path.write_text(f"{cl.USER_KEY}={user}\n{cl.PASSWORD_KEY}={password}\n")
    return path


@pytest.fixture
def fake_toolbox(monkeypatch):
    """Record login calls; the stored login is valid only if this password was given."""
    calls = []
    state = {"stored": None}

    def fake_login(**kwargs):
        calls.append(kwargs)
        print(
            f"toolbox chatter for {kwargs.get('username')} / {kwargs.get('password')}"
        )
        if kwargs.get("check_credentials_valid"):
            return state["stored"] == PASSWORD
        state["stored"] = kwargs.get("password")
        return True

    monkeypatch.setattr(copernicusmarine, "login", fake_login)
    return calls


def run_cli(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["croco-copernicus-login", *args])
    return cli.main()


def test_missing_file(repo, fake_toolbox):
    with pytest.raises(FileNotFoundError, match="create it"):
        cl.login(repo / ".secrets" / "copernicusmarine.env")
    assert fake_toolbox == []


def test_missing_key(repo, fake_toolbox):
    f = repo / ".secrets" / "copernicusmarine.env"
    f.write_text(f"{cl.USER_KEY}={USER}\n")
    with pytest.raises(ValueError, match=cl.PASSWORD_KEY):
        cl.login(f)
    assert fake_toolbox == []


def test_not_ignored_by_git(tmp_path, fake_toolbox):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    f = write_secrets(tmp_path / "copernicusmarine.env")
    with pytest.raises(RuntimeError, match="not ignored by git"):
        cl.login(f)
    assert fake_toolbox == []


def test_successful_login(repo, fake_toolbox):
    f = write_secrets(repo / ".secrets" / "copernicusmarine.env")
    assert cl.login(f) is True
    assert fake_toolbox[0] == {
        "username": USER,
        "password": PASSWORD,
        "force_overwrite": True,
    }
    assert fake_toolbox[1] == {"check_credentials_valid": True}


def test_invalid_credentials(repo, fake_toolbox):
    f = write_secrets(repo / ".secrets" / "copernicusmarine.env", password="wrong")
    assert cl.login(f) is False


def test_check_only_reads_no_file(repo, fake_toolbox):
    assert cl.login(repo / ".secrets" / "absent.env", check_only=True) is False
    assert fake_toolbox == [{"check_credentials_valid": True}]


def test_if_present_without_file(repo, fake_toolbox, monkeypatch, capsys):
    code = run_cli(
        monkeypatch, "--if-present", "--secrets", str(repo / ".secrets" / "absent.env")
    )
    assert code == 0
    assert capsys.readouterr().out == ""
    assert fake_toolbox == []


def test_cli_never_prints_credentials(repo, fake_toolbox, monkeypatch, capsys):
    f = write_secrets(repo / ".secrets" / "copernicusmarine.env")
    code = run_cli(monkeypatch, "--secrets", str(f))
    out = capsys.readouterr()
    assert code == 0
    assert out.out == "Copernicus Marine credentials: valid\n"
    assert PASSWORD not in out.out + out.err
    assert USER not in out.out + out.err
