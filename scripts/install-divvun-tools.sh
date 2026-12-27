#!/bin/bash

source ~/.zprofile

set -euo pipefail

# The version the Linux image in divvun-actions pins (docker/versions.ts).
RCODESIGN_VERSION=0.29.0
# The last kbdgen that gives phone keyboards .bhfst spellers, as the Divvun
# Keyboards app reads them. v4-latest's names proofing packages, and only the
# Dev Keyboards app's builds take that, themselves. The Linux image has this
# tag too (docker/tools/kbdgen.ts): change the two together.
KBDGEN_TAG=bhfst-spellers
TARGET=aarch64-apple-darwin
# An installer outto makes is a copy of outto's own binaries, so only the
# universal ones make installers that start on Intel Macs too.
OUTTO_TARGET=universal-apple-darwin
OUTTO_TAG=dev-latest
# Require build 48 or later from outto's dev-latest rolling release.
OUTTO_MIN_BUILD=48

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

sudo mkdir -p /usr/local/bin /usr/local/libexec

# Prints the download URL of the first asset on a GitHub release whose name
# matches a pattern, or fails saying there is none. The rolling releases put a
# build timestamp in the name. Assign what it prints before using it: inside
# another command's arguments, set -e does not see it fail.
release_asset() {
  local release
  release=$(curl -fsSL "https://api.github.com/repos/$1/releases/tags/$2") || return 1
  jq -er --arg pattern "$3" \
    'first(.assets[] | select(.name | test($pattern)) | .browser_download_url)' <<<"$release" || {
    echo "ERROR: $1's release $2 has no asset matching $3" >&2
    return 1
  }
}

curl -fsSL "https://github.com/indygreg/apple-platform-rs/releases/download/apple-codesign%2F$RCODESIGN_VERSION/apple-codesign-$RCODESIGN_VERSION-macos-universal.tar.gz" |
  tar -xz -C "$tmp" --strip-components 1
sudo install -m 0755 "$tmp/rcodesign" /usr/local/bin/rcodesign

# kbdgen is published as a bare binary.
kbdgen=$(release_asset divvun/kbdgen "$KBDGEN_TAG" "^kbdgen_${TARGET}_")
curl -fsSL "$kbdgen" -o "$tmp/kbdgen"
sudo install -m 0755 "$tmp/kbdgen" /usr/local/bin/kbdgen

# outto looks for its helpers in ../libexec, so its bin and libexec stay siblings.
outto=$(release_asset divvun/outto "$OUTTO_TAG" "^outto_${OUTTO_TARGET}_.*[.]tgz\$")
outto_build_pattern='(\+|%2[Bb])build\.([0-9]+)\.tgz$'
if [[ "$outto" =~ $outto_build_pattern ]]; then
  outto_build="${BASH_REMATCH[2]}"
else
  outto_build=""
fi
if [[ -z "$outto_build" ]] || (( 10#$outto_build < OUTTO_MIN_BUILD )); then
  echo "ERROR: divvun/outto's release $OUTTO_TAG asset ($outto) must be build $OUTTO_MIN_BUILD or later" >&2
  exit 1
fi
curl -fsSL "$outto" |
  sudo tar -xz --no-same-owner -C /usr/local --strip-components 1

/usr/local/bin/rcodesign --version
/usr/local/bin/kbdgen --version
/usr/local/bin/outto --version
test -x /usr/local/libexec/outto-gui
