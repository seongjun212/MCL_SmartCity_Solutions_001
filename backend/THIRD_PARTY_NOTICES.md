# Third-Party Notices

This document is an initial open-source license notice draft for the Hoengseong
Childcare Platform PoC (횡성군 아이키움 생활 플랫폼 PoC). It is intended for
internal review and is not legal advice. A separate legal and open-source
compliance review is required before delivery or commercial use.

The versions and license identifiers below were read from the installed Python
distribution metadata on 2026-07-06. Dependency declarations were checked
against `pyproject.toml`.

## Backend Dependencies

| Package | Version | License | Source / Note |
|---|---:|---|---|
| FastAPI | 0.139.0 | MIT | Installed package `License-Expression` metadata |
| Uvicorn | 0.49.0 | BSD-3-Clause | Installed package `License-Expression` metadata |
| SQLModel | 0.0.39 | MIT | Installed package `License-Expression` metadata |
| SQLAlchemy | 2.0.51 | MIT | Installed package `License` metadata |
| Alembic | 1.18.5 | MIT | Installed package `License-Expression` metadata |
| Pydantic | 2.13.4 | MIT | Installed package `License-Expression` metadata |
| pydantic-settings | 2.14.2 | MIT | Installed package `License-Expression` metadata and classifier |
| psycopg | 3.3.4 | LGPL-3.0-only | Installed package `License-Expression` metadata |
| psycopg-binary | 3.3.4 | LGPL-3.0-only | Installed by the declared `psycopg[binary]` extra; package metadata |
| python-dotenv | 1.2.2 | BSD-3-Clause | Installed package `License` metadata; used through settings support |
| Typer | 0.26.8 | MIT | Installed package `License-Expression` metadata |
| pytest | 8.4.2 | MIT | Installed package `License` metadata and classifier; development dependency |
| HTTPX | 0.28.1 | BSD-3-Clause | Installed package `License` metadata and classifier; development dependency |

This draft lists the declared backend dependencies and the specifically reviewed
core transitive dependencies. It is not yet a complete transitive dependency or
license-text inventory.

## Mobile Dependencies

The following direct dependencies are declared in `mobile/package.json`. License
values were checked from the exact-version `license` field returned by the npm
registry on 2026-07-06. The system Node 12 is unsupported by Expo SDK 57; mobile
commands require Node 20 LTS with a resolved version of at least 20.19.4.

| Package | Version | License | Source / Note |
|---|---:|---|---|
| Expo | 57.0.2 | MIT | `mobile/package.json`; npm registry package metadata |
| expo-secure-store | 57.0.0 | MIT | `mobile/package.json`; npm registry package metadata |
| React | 19.2.3 | MIT | `mobile/package.json`; npm registry package metadata |
| React Native | 0.86.0 | MIT | `mobile/package.json`; npm registry package metadata |
| @types/react | 19.2.17 | MIT | Installed from `~19.2.2`; lockfile and npm registry metadata |
| TypeScript | 5.9.3 | Apache-2.0 | Installed from `~5.9.2`; lockfile and npm registry metadata |

## Admin Web Dependencies

No `admin-web` directory or `admin-web/package.json` was found. No admin-web
package, version, or license is asserted. All admin-web dependency information is
marked **확인 필요** until an actual package manifest is added.

## Items Requiring Further Review

- LGPL or other copyleft direct/transitive dependency obligations: **확인 필요**.
- Complete npm transitive dependency licenses and notices: **확인 필요**.
- Production legal/open-source review: required before delivery or commercialization.
- Generate a complete production dependency inventory, including all transitive
  dependencies and bundled optional Uvicorn packages.
- Collect and preserve the full license and notice texts required by each
  dependency, not only SPDX-style identifiers.
- Confirm the LGPL-3.0-only obligations for `psycopg` and `psycopg-binary` in the
  intended distribution model.
- Use Node 20.19.4 or newer for subsequent installs and review the complete mobile
  transitive dependency inventory recorded in the generated lockfile.
- Review the 10 moderate-severity findings reported by `npm install`/audit;
  do not apply breaking `npm audit fix --force` changes without compatibility testing.
- Review Vite and all admin-web dependencies when an actual
  `admin-web/package.json` is added (**확인 필요**).
- Re-run the metadata review against the exact locked versions used for delivery.
