# Local Fixes Applied to the FoodTraze Runtime (2026-12-04)

Upstream `hyperledger-foodtraze/foodtraze-network` is used **as-is** per ADR-SFT-002, except for
the runtime fixes below. Each is a bug fix, not a fork of behavior. If upstream releases fixes,
re-check these spots when re-pinning.

## 1. Fabric binaries for macOS — `scripts/setup-fabric-binaries-darwin.sh` (repo root)

- **Problem:** upstream `bin/` ships Linux x86-64 binaries → `exec format error` on macOS; the
  network script aborts with *"Peer binary and configuration files not found"*.
- **Fix:** install official darwin-amd64 binaries (Fabric 2.5.16, Fabric CA 1.5.22) into `bin/`;
  upstream Linux binaries preserved in `bin-linux-x86_64-orig/`. `config/` untouched.

## 2. Missing port in `food-traze-network/organizations/fabric-ca/registerEnroll.sh` (line 57)

- **Problem:** org1 peer1 MSP enrollment used `https://peer1:peer1pw@localhost:` (empty port) →
  `invalid host` error, peer1 MSP missing, later `cp` failures.
- **Fix:** port restored to `:7054` (matches the TLS enrollment on line 82).

## 3. org4/org5 CA state missing from `networkDown` cleanup — `food-traze-network/network.sh`

- **Problem:** upstream `networkDown()` removes generated CA state for org1, org2, ordererOrg and
  addOrg3-org3 — but **not** for org4/org5 (added later by FoodTraze). Their checked-in
  `fabric-ca-server.db` + CA certs (expired **2024-08-24**) were reused on every bring-up, so all
  org4/org5 enrollments failed with `x509: certificate has expired`, missing MSPs cascaded into a
  `configtxgen` panic (`proto: Marshal called with nil`) at the genesis block.
- **Fix:** cleanup lines for `organizations/fabric-ca/org4` and `.../org5` added to `networkDown()`.
  Fresh CA state is now generated on every `./startNetwork.sh`.

## 4. Hardcoded nonexistent collections config — `food-traze-network/scripts/deployCC.sh`

- **Problem:** `approveformyorg`, `checkcommitreadiness` and `commit` hardcoded
  `--collections-config ../private-data/collections_config.json` — a file upstream never
  committed (the commented-out original lines use the `${CC_COLL_CONFIG}` variable, default: none).
  Every approval/commit failed with *"could not read file"*.
- **Fix:** restored `${CC_COLL_CONFIG}` in the three commands. The `traze` chaincode uses no
  private data (no `Get/PutPrivateData` calls), so no collections config is needed.

## 5. Botched `checkcommitreadiness` line + swallowed install errors — same file

- **Problem:** the active `checkcommitreadiness` line was an upstream concatenation of
  `checkcommitreadiness … peer lifecycle chaincode commit …` (invalid). Separately,
  `installChaincode` ran `infoln "res"` **before** `res=$?`, so install failures were reported as
  success.
- **Fix:** single `checkcommitreadiness` command restored; exit code captured before logging.

## 6. KNOWN BLOCKER — chaincode image build via Docker Desktop socket proxy (macOS)

- **Symptom:** `peer lifecycle chaincode install` fails with
  `docker image build failed: write unix @->/run/host-services/docker.proxy.sock: write: broken pipe`.
- **Scope:** the network itself is healthy (5 CAs, 4 peers, orderer, CouchDB, `foodtraze-channel`
  created/joined, anchor peers set). Only the chaincode **image build** fails — builds started
  by the peer through the mounted `/var/run/docker.sock`. Host-side `docker build` with the same
  18MB context works fine; `hyperledger/fabric-ccenv` is pre-pulled; the chaincode compiles
  offline (`go build ./...` OK against the vendored deps).
- **Workarounds (try in order):**
  1. Restart Docker Desktop (clears a stuck `docker.proxy.sock`), then re-run
     `./network.sh deployCC -ccn traze -ccp ../food-traze-common/ -ccl go`.
  2. Deploy the chaincode as **chaincode-as-a-service** (Fabric external builder + a running
     `shim.ChaincodeServer` container) — bypasses the peer's docker build entirely. Requires a
     small additive server entrypoint over the same `traze` SmartContract.
- **Status:** open (R-SFT-013 platform friction). Does not block platform development.

## Verification (2026-12-04)

- `peer`, `configtxgen`, `cryptogen`, `fabric-ca-client` all report darwin/amd64 and run.
- After fixes: 5 CA orgs enroll cleanly; genesis block, `foodtraze-channel`, and `traze`
  chaincode deployment proceed (see README "Runtime workspace" for status).
