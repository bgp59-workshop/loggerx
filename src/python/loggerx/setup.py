"""Sets the version from the project's SEMVER file, see AGENTS.md, and the
build directory, see specs/project-layout.md, and regenerates
docs/PythonAPI.md when it builds the package."""

import re
import shutil
import subprocess
import sys
from pathlib import Path

from setuptools import setup
from setuptools.command.bdist_wheel import bdist_wheel
from setuptools.command.build_py import build_py


def _version() -> str:
    here = Path(__file__).resolve().parent
    semver = here.parents[2] / "SEMVER"
    if semver.is_file():
        return semver.read_text().strip()
    # Built from an sdist, outside the repository: PKG-INFO has the version.
    pkg_info = (here / "PKG-INFO").read_text()
    return re.search(r"^Version: (\S+)$", pkg_info, re.MULTILINE).group(1)


def _build_base() -> Path | None:
    """Returns the directory of this version in the project's build area, or
    None outside the repository, e.g. in an sdist."""
    root = Path(__file__).resolve().parents[3]
    if not (root / "SEMVER").is_file():
        return None
    return root / "build" / "loggerx" / "python" / "noarch" / _version()


def _options() -> dict[str, dict[str, str]]:
    """Returns the options that put the build directory, and loggerx.egg-info
    in it, in the project's build area. Outside the repository, e.g. from an
    sdist, they are the default ones."""
    build_base = _build_base()
    if build_base is None:
        return {}
    build_base.mkdir(parents=True, exist_ok=True)  # egg_info requires it
    return {
        "build": {"build_base": str(build_base)},
        "egg_info": {"egg_base": str(build_base)},
    }


class _BdistWheel(bdist_wheel):
    """Empties the build directory, then builds the wheel: setuptools packs
    whatever is there, including modules since removed from the sources."""

    def run(self) -> None:
        build_base = _build_base()
        if build_base is not None:
            shutil.rmtree(build_base)
            build_base.mkdir()
        super().run()


class _BuildPy(build_py):
    """Regenerates docs/PythonAPI.md, then builds. It leaves the doc alone in
    an editable install, and outside the repository, e.g. from an sdist."""

    def run(self) -> None:
        here = Path(__file__).resolve().parent
        generator = here / "tools" / "gen_api_md.py"
        in_repo = (here.parents[2] / "docs" / "PythonAPI.md").is_file()
        if not self.editable_mode and in_repo and generator.is_file():
            subprocess.run([sys.executable, str(generator)], check=True)
        super().run()


setup(
    version=_version(),
    options=_options(),
    cmdclass={"bdist_wheel": _BdistWheel, "build_py": _BuildPy},
)
