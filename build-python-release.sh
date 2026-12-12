#!/usr/bin/env bash
#
# Build the Python wheel of the version in the SEMVER file into release/; see
# "Releases" in specs/project-layout.md.

set -euo pipefail

usage() {
    cat <<USAGE
Usage: ${0##*/}

Build the Python wheel of the version in the SEMVER file into release/, and
regenerate docs/PythonAPI.md. It uses the Python of .python/bin, if any, else
python3 from the PATH, with the dev tools of src/python/loggerx installed.

  -h, --help  show this help
USAGE
}

die() {
    echo "${0##*/}: $*" >&2
    exit 1
}

case "${1-}" in
    "") ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
esac

cd "$(dirname "${BASH_SOURCE[0]}")"
root=$PWD
src=src/python/loggerx
doc=docs/PythonAPI.md

python=$root/.python/bin/python
[[ -x $python ]] || python=$(command -v python3) || die "no python3"

# -P: don't take the build/ directory here for the build module.
"$python" -P -c 'import build.__main__' 2>/dev/null ||
    die "$python has no build module, run: $python -m pip install -e '$src[dev]'"

(cd "$src" && "$python" -P -m build --wheel --outdir "$root/release" .)

# The build regenerates the doc:
if [[ -n $(git status --porcelain -- "$doc") ]]; then
    echo "${0##*/}: $doc has uncommitted changes, commit it before tagging the release" >&2
fi
