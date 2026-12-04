#!/bin/bash
# SomaFoodTracking — FoodTraze runtime setup: install macOS Fabric binaries
#
# The upstream foodtraze-network repo bundles Linux x86-64 Fabric binaries in bin/,
# which fail on macOS ("exec format error"). This script keeps the upstream binaries
# (renamed bin-linux-x86_64-orig/) and installs official darwin-amd64 binaries for
# Hyperledger Fabric (2.5.x) and Fabric CA (1.5.x) into bin/.
#
# Usage: ./scripts/setup-fabric-binaries-darwin.sh   (run from repository root of foodtraze-network)
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
NETWORK_ROOT="${REPO_ROOT}/foodtraze-network"
cd "${NETWORK_ROOT}"

OS_ARCH="darwin-amd64"
[ "$(uname -m)" = "arm64" ] && OS_ARCH="darwin-arm64"

resolve_latest() {  # repo, regex -> latest matching release tag (without v)
  curl -s "https://api.github.com/repos/$1/releases" | python3 -c "
import sys, json, re
releases = json.load(sys.stdin)
pat = re.compile(r'^v$2')
for r in releases:
    if not r.get('draft') and pat.match(r['tag_name']):
        print(r['tag_name'].lstrip('v')); break
"
}

FABRIC_VER="${FABRIC_VER:-$(resolve_latest hyperledger/fabric '2\.5\.')}"
CA_VER="${CA_VER:-$(resolve_latest hyperledger/fabric-ca '1\.5\.')}"
echo "Installing Fabric ${FABRIC_VER} and Fabric CA ${CA_VER} (${OS_ARCH})"

TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT

curl -sSL -f -o "${TMP}/fabric.tgz" \
  "https://github.com/hyperledger/fabric/releases/download/v${FABRIC_VER}/hyperledger-fabric-${OS_ARCH}-${FABRIC_VER}.tar.gz"
curl -sSL -f -o "${TMP}/fabric-ca.tgz" \
  "https://github.com/hyperledger/fabric-ca/releases/download/v${CA_VER}/hyperledger-fabric-ca-${OS_ARCH}-${CA_VER}.tar.gz"

mkdir -p "${TMP}/fab" "${TMP}/ca"
tar xzf "${TMP}/fabric.tgz" -C "${TMP}/fab"
tar xzf "${TMP}/fabric-ca.tgz" -C "${TMP}/ca"

# Preserve upstream Linux binaries, then install macOS ones (bin/ only — never touch config/)
if [ -d bin ] && [ ! -d bin-linux-x86_64-orig ]; then
  mv bin bin-linux-x86_64-orig
fi
mkdir -p bin
cp -f "${TMP}/fab/bin/"* bin/
cp -f "${TMP}/ca/bin/"* bin/
chmod +x bin/*

echo "--- verification ---"
./bin/peer version
./bin/configtxgen -version
./bin/cryptogen version
./bin/fabric-ca-client version
echo "OK: macOS Fabric binaries installed in ${NETWORK_ROOT}/bin"
