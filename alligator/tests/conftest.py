"""Shared test setup: the `slow` marker (tests that compile or run CROCO)."""

import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--runslow", action="store_true", help="also run tests marked slow"
    )


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: compiles or runs CROCO; needs --runslow")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--runslow"):
        return
    skip = pytest.mark.skip(reason="slow; use --runslow")
    for item in items:
        if "slow" in item.keywords:
            item.add_marker(skip)
