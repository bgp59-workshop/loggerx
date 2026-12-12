#!/usr/bin/env bash
#
# Tag the current commit with the version from the SEMVER file and push the
# tags; see "Releases" in specs/project-layout.md.

set -euo pipefail

usage() {
    cat <<USAGE
Usage: ${0##*/} [--force]

Tag the head of main with vSEMVER and src/go/loggerx/vSEMVER, where SEMVER is
the content of the SEMVER file, and push the tags. The current branch must be
main, clean and in sync with its upstream.

  --force     move the tags if they already exist, locally or on the remote
  -h, --help  show this help
USAGE
}

die() {
    echo "${0##*/}: $*" >&2
    exit 1
}

force=
while [[ $# -gt 0 ]]; do
    case "$1" in
        --force) force=1 ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
    shift
done

cd "$(dirname "${BASH_SOURCE[0]}")"

# Version, in semver form without a build ID:
semver=$(cat SEMVER)
semver_re='^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-[0-9A-Za-z-]+(\.[0-9A-Za-z-]+)*)?$'
[[ $semver =~ $semver_re ]] || die "invalid version in SEMVER: '$semver'"
tags=("v$semver" "src/go/loggerx/v$semver")

# On main, clean and in sync with upstream:
branch=$(git symbolic-ref --quiet --short HEAD) || die "detached HEAD, expected branch main"
[[ $branch == main ]] || die "on branch $branch, expected main"

status=$(git status --porcelain)
[[ -z $status ]] || die "the working tree is not clean:"$'\n'"$status"

remote=$(git config branch.main.remote) || die "main has no upstream"
git fetch --quiet --no-tags "$remote"
head=$(git rev-parse HEAD)
upstream=$(git rev-parse --verify --quiet 'main@{upstream}') || die "main has no upstream"
[[ $head == "$upstream" ]] || die "main is not in sync with its upstream"

# The tags must not exist, locally or on the remote, unless forced:
if [[ -z $force ]]; then
    existing=
    for tag in "${tags[@]}"; do
        if git show-ref --verify --quiet "refs/tags/$tag"; then
            existing+=$'\n'"  $tag (local)"
        fi
        # Assigned on its own line, so that a failure to reach the remote is fatal:
        found=$(git ls-remote "$remote" "refs/tags/$tag")
        if [[ -n $found ]]; then
            existing+=$'\n'"  $tag ($remote)"
        fi
    done
    [[ -z $existing ]] || die "tags already exist, use --force to move them:$existing"
fi

# Push first, all or nothing, and tag locally only if that succeeds, so that a
# failed push leaves no local tags behind:
refspecs=()
for tag in "${tags[@]}"; do
    refspecs+=("$head:refs/tags/$tag")
done
git push --atomic ${force:+--force} "$remote" "${refspecs[@]}"
for tag in "${tags[@]}"; do
    git tag --no-sign --force "$tag" "$head" >/dev/null
done

echo "Tagged $head:"
printf '  %s\n' "${tags[@]}"
