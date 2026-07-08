# Security Notes

This is an internal PoC security review note, not a production security
assessment or legal advice.

## Mobile npm audit

`npm audit --json` was run against `mobile/package-lock.json` on 2026-07-06.

- Total findings: 10 moderate, 0 high, 0 critical.
- The findings are in Expo and its transitive build/tooling chain:
  `@expo/cli`, `@expo/config`, `@expo/config-plugins`,
  `@expo/inline-modules`, `@expo/local-build-cache-provider`,
  `@expo/metro-config`, `@expo/prebuild-config`, `uuid`, and `xcode`.
- The `uuid` finding is GHSA-w5hq-g745-h8pq, reached through the Expo/Xcode
  tooling dependency chain.
- npm proposes an Expo 46.0.21 semver-major change for most findings. That is
  incompatible with the current Expo SDK 57 application baseline and is not an
  acceptable automatic fix.
- `npm audit fix --force` was not run. Any dependency change requires Expo SDK,
  React Native, SecureStore, build, and device regression testing.

Re-run `npm audit` before delivery or commercialization and assess whether the
affected tooling is reachable in the production build and distribution model.

## Backend and authentication

- `python -m pip check` reports no dependency conflicts. It is not a
  vulnerability scanner.
- Passwords use salted PBKDF2-HMAC-SHA256; plaintext passwords are not stored.
- PoC bearer tokens have an expiry and can be deactivated on logout.
- Token rotation, login attempt limiting, account recovery, email verification,
  OAuth, security monitoring, and production audit logging are outside the PoC
  scope and must be implemented before production use.
- Resident registration numbers, detailed addresses, health data, actual income
  amounts, and evidence documents are not collected.
