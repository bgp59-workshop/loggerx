"""Sets the version from the project's SEMVER file; see AGENTS.md."""

import re
from pathlib import Path

from setuptools import setup


def _version() -> str:
    here = Path(__file__).resolve().parent
    semver = here.parents[2] / "SEMVER"
    if semver.is_file():
        return semver.read_text().strip()
    # Built from an sdist, outside the repository: PKG-INFO has the version.
    pkg_info = (here / "PKG-INFO").read_text()
    return re.search(r"^Version: (\S+)$", pkg_info, re.MULTILINE).group(1)


setup(version=_version())
