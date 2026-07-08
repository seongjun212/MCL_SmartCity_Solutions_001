# Security Notes

This document records security limitations found during the Hoengseong
Childcare Platform PoC. It is an internal review note, not a production security
assessment or legal advice.

## Mobile npm audit

`npm audit --json` was run against `mobile/package-lock.json` on 2026-07-06.

- Findings: 10 moderate, 0 high, 0 critical.
- Affected packages are Expo and its transitive build/tooling chain:
  `@expo/cli`, `@expo/config`, `@expo/config-plugins`,
  `@expo/inline-modules`, `@expo/local-build-cache-provider`,
  `@expo/metro-config`, `@expo/prebuild-config`, `uuid`, and `xcode`.
- The `uuid` finding is GHSA-w5hq-g745-h8pq through Expo/Xcode tooling.
- npm proposes an Expo semver-major change for most findings. Therefore
  `npm audit fix --force` was not run.
- Re-run `npm audit` and review production reachability before delivery or
  commercialization.

Expo SDK 57 cannot run on the system Node 12. The installed dependency engine
requirements accept Node 20.19.4 or newer in the Node 20 LTS line; use the
project `.nvmrc` and verify the resolved patch version before mobile commands.

## Backend and authentication

- `python -m pip check` reports no dependency conflicts; it is not a
  vulnerability scanner.
- Passwords use salted PBKDF2-HMAC-SHA256 and plaintext is not stored.
- PoC bearer tokens have an expiry and logout deactivation.
- Before production use, implement and review token rotation, refresh tokens,
  login attempt limiting, account lockout, password reset, email verification or
  identity confirmation, session expiration policy, audit logs, HTTPS deployment,
  and secrets/environment-variable management.
- OAuth, account recovery, production monitoring, and full operational access
  controls remain outside the PoC scope.
- Resident registration numbers, detailed addresses, health data, actual income
  amounts, and evidence documents are not collected.

This PoC validates functional flows only. It must not be used as
production-grade authentication or operational security.
