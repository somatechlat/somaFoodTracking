# SFT-19 — Endpoint Protection & Acceptable Use Policy

**Document ID:** SFT-19 · **Version:** 1.0 · **Date:** 2026-12-05
**Status:** In force · **Owner:** Security Owner (holder: Platform Owner, `docs/00_QUALITY_MANUAL.md` §8)
**Next review:** 2027-06-04
**Normative:** ISO/IEC 27001:2022 **A.5.10** (acceptable use), **A.5.11** (return of assets),
**A.7.9** (security of assets off-premises); cross-ref A.6.5/A.6.7 (people), A.8.1 (user endpoint
devices), A.7.7 (clear desk/screen), A.7.14 (secure disposal)
**Closes:** G-SEC-09 (`docs/09_SECURITY_AND_PRIVACY.md` §11)

---

## 1. Scope

This policy applies to **everyone** with access to SomaFoodTracking assets — the Platform Owner,
any future staff/contractors, and operators of AI agents acting on the project — and to **every
device** used to access them: developer machines, ops hosts, and any workstation that touches the
repository, `somafoodtracking/secrets.json`, databases, or tenant data.

SomaFoodTracking assets include: the git repository and its history; `somafoodtracking/secrets.json`
and any copy of it; database dumps (`backups/`, `docs/18` §11); production/dev environments
(`somafoodtracking-postgres`, container runtime); tenant data (Business confidential / Sensitive
classes, `docs/09` §4); and external integration credentials (SOMA AI / Agent Zero, bridge webhook,
Odoo).

## 2. Acceptable use of information and other associated assets (A.5.10)

1. **Company use.** Access to these assets is granted for SomaFoodTracking work. Limited personal
   use of company devices is tolerated if it creates no security or legal risk.
2. **Secrets never travel in plaintext channels.** No credentials, keys, tokens or
   `secrets.json` contents in code, commits, chat, e-mail, tickets, screenshots or docs. Delivery
   of a newly issued secret happens once, over a secret channel (e.g. password manager share), and
   is then forgotten (`docs/18` PB-1). CI must never receive product secrets — it generates its own
   throwaway `secrets.json` (`.github/workflows/ci.yml`).
3. **No shared accounts.** Every human has their own identity (`apps/identity/models.py::SomaUser`);
   machine actors use their own scoped API key (`APICredential`). Never share a password or key.
4. **Do not weaken security controls.** No disabling of full-disk encryption, screen lock, firewall,
   OS updates, TLS verification (`docs/09` §5.4 — verification is never disabled), or CI security
   gates (`docs/09` §5.1). Temporary exceptions require Security Owner approval and a written
   expiry (§6).
5. **No unauthorized tooling on sensitive hosts.** On machines that hold `secrets.json` or database
   access: no cracked/unlicensed software, no browser extensions beyond the standard set, no
   unvetted MCP servers or AI tools that can read the workspace without Security Owner approval.
6. **Production is read-mostly.** No manual data mutation in production outside reviewed code paths
   or break-glass (`docs/18` §8). No scanning/load-testing of production without approval.
7. **Report immediately** anything suspicious — lost device, suspected malware, leaked key, phishing
   — to the Security Owner (`security@somatech.dev`); triage per `docs/18` §3. Reporting in good
   faith is never penalized; not reporting is a policy violation.
8. **Legal.** No unlawful content, no copyright infringement, no processing of personal data
   outside documented purposes (`docs/09` §8, LOPDP).

## 3. Developer-machine baseline (A.7.9, A.8.1)

A machine may hold `somafoodtracking/secrets.json` **only** if it meets all of the following.
The Security Owner may request verification evidence at any time (a screenshot of the check
commands below suffices).

| # | Requirement | Verification (macOS / Linux) |
|---|---|---|
| 1 | Full-disk encryption enabled (FileVault / LUKS / BitLocker) | `fdesetup status` → *FileVault is On* · `cryptsetup status <dev>` → *type: LUKS* · `manage-bde -status` |
| 2 | Screen lock with password ≤ 5 minutes idle; lock on sleep/screensaver | System Settings → Lock Screen (macOS) · `gsettings get org.gnome.desktop.screensaver lock-delay` (Linux) |
| 3 | OS and browser auto-updates on; reboot within 7 days of a critical patch | OS update settings |
| 4 | Host firewall on; SSH (if enabled) key-only, no password login | `socketfilterfw --getglobalstate` (macOS) · `ufw status`/`firewall-cmd --state` (Linux) |
| 5 | Endpoint protection: OS built-in (XProtect/Defender) enabled; EDR where provided (A.8.7 residual) | OS security panel |
| 6 | `somafoodtracking/secrets.json` exists only at the repo path, mode `600`, owner = the developer | `ls -l somafoodtracking/secrets.json` → `-rw-------` |
| 7 | Workspace excluded from cloud sync (iCloud Drive, Dropbox, OneDrive, Google Drive) and from any unencrypted backup | sync-client exclusion settings; Time Machine/backup encryption on |
| 8 | Device auto-locks and has disk encryption also when traveling (see §5) | per rows 1–2 |

Additional rules for those hosts:

- `secrets.json` is never copied to removable media, chat, e-mail, or another machine. To provision
  a second machine, run `uv run python scripts/init_secrets.py` there and provision its values
  through the secret channel, or move the file once over an encrypted channel and delete the source
  copy.
- Database dumps (`backups/`) are Business confidential: same handling as `secrets.json` (row 6–7).
- Repositories live on the encrypted volume; no clones on shared/network drives.
- Clear screen when leaving the desk (A.7.7): locking is the default; never leave a privileged
  shell (DB session, `manage.py shell`) unlocked.

## 4. Asset return & offboarding checklist (A.5.11, A.6.5)

Executed on the last working day (planned departure) or immediately (involuntary/lost device).
Owner: Security Owner executes; the departing person confirms completion.

| # | Action | How / evidence | Done |
|---|---|---|---|
| 1 | Return all company devices and hardware | physical handover logged | ☐ |
| 2 | **Remove `somafoodtracking/secrets.json` from every machine** | `rm secrets.json` (with FDE on, deletion renders it unrecoverable); verify `test ! -f somafoodtracking/secrets.json`; also purge `backups/` dumps | ☐ |
| 3 | Revoke machine API keys | `APICredential.objects.filter(user=<user>).update(is_active=False)` (`apps/identity/models.py`) — or per key per PB-1 in `docs/18` | ☐ |
| 4 | Deactivate the platform identity | `SomaUser.is_active = False` (`apps/identity/models.py`; login path checks this flag) | ☐ |
| 5 | Remove GitHub/repository access and any CI secrets held personally | org/member settings; rotate `SOMA_*` repo secrets if shared | ☐ |
| 6 | Remove SSH keys, GPG keys, API tokens from the departing machine and from services | service settings; delete authorized_keys entries | ☐ |
| 7 | Rotate every secret the person knew (DB password, `SECRET_KEY` if ever shared, AI key, webhook URL, vendor logins) | edit `secrets.json` in place + restart (`docs/09` §5.2) | ☐ |
| 8 | Sign out of cloud/vendor consoles (Odoo, Agent Zero, hosting, DNS, e-mail) and transfer ownership | vendor admin | ☐ |
| 9 | Re-image or crypto-erase returned devices before reuse/disposal (A.7.14) | OS reinstall with erase, or vendor wipe certificate | ☐ |
| 10 | Final awareness check: no project data in personal accounts/drives; NDA obligations survive (A.6.6) | written confirmation | ☐ |

## 5. Remote & off-premises work (A.6.7, A.7.9)

- The §3 baseline applies everywhere the machine goes; travel does not relax it.
- Do not work on Sensitive/Fiscal data over untrusted networks (cafés, shared Wi-Fi) without a
  trusted VPN; prefer phone tethering.
- Never work with `secrets.json` visible in public spaces (shoulder-surfing; A.7.7).
- A lost/stolen device is a security incident: report immediately (`docs/18` §2–§3). Assume
  `secrets.json` was exposed and execute PB-1/PB-3/PB-4 rotations (`docs/18` §5–§6).

## 6. Enforcement, exceptions & review

- Violations are handled per the disciplinary process `[VERIFY]` (A.6.4, employment terms) and
  always as an incident when data may be exposed.
- Exceptions: written request to the Security Owner; granted with compensating controls and a hard
  expiry ≤ 30 days; recorded in the incident/risk register (`docs/10_RISK_REGISTER.md`).
- This policy is reviewed at least annually (next: 2027-06-04) and after any endpoint-related
  incident. Acceptance by all personnel with access is recorded on onboarding (A.6.3 workflow
  `[VERIFY]`); until an HR record exists, the git history of this document is the acceptance
  baseline.
