"""The CLI's `foxreach>=` floor must be the SDK version it is built against.

The commands import names the SDK added in a release (for example
`VariantCreate` in sequences.py, new in 0.6.0), so a floor below the sibling
SDK lets pip install a combination that fails on import. Runs only in the
monorepo, where integrations/sdk-python sits next to this package.
"""

import os
import re

import pytest

HERE = os.path.dirname(__file__)
CLI_PYPROJECT = os.path.join(HERE, "..", "pyproject.toml")
SDK_PYPROJECT = os.path.join(HERE, "..", "..", "sdk-python", "pyproject.toml")


def _read(path: str) -> str:
    with open(path) as fh:
        return fh.read()


@pytest.mark.skipif(not os.path.exists(SDK_PYPROJECT), reason="sibling sdk-python not present (mirror repo)")
def test_sdk_floor_matches_sibling_sdk_version():
    floor = re.search(r'"foxreach>=([^"]+)"', _read(CLI_PYPROJECT))
    sdk = re.search(r'^version\s*=\s*"([^"]+)"', _read(SDK_PYPROJECT), re.MULTILINE)
    assert floor and sdk
    assert floor.group(1) == sdk.group(1)


def test_cli_version_sources_agree():
    import foxreach_cli
    version = re.search(r'^version\s*=\s*"([^"]+)"', _read(CLI_PYPROJECT), re.MULTILINE)
    assert version and version.group(1) == foxreach_cli.__version__
