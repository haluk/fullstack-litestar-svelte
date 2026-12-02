# Template features for general availability — design

Date: 2026-12-02
Status: draft, awaiting approval (owner questions answered)

## Intent

`fullstack-litestar-svelte` is a public Copier template meant for general availability: anyone
should be able to generate a project, get a working, production-shaped app, and remove what they
don't need. This round adds quality, security and developer-experience features to generated
projects, and three generation-time switches so heavier features can be left out.

What success looks like:

- Every switch combination generates a project that passes its own CI gates (lint, types, tests,
  build, audits, scans) with no manual fixes.
- Features that cost a user nothing to keep are always on; features with real weight or
  opinion are switches with sensible defaults.
- The frontend and backend can't silently drift apart (generated API types).

## Goals

1. **Copier switches** (approach A, chosen by the owner):
   - `include_examples` (bool, default `true`): the sample `items` CRUD and `dashboard`
     aggregate, end to end.
   - `opentelemetry` (bool, default `true`): distributed tracing, plus Jaeger in the dev stack.
   - `i18n` (bool, default `false`): Paraglide translations.
2. **Always on** in generated projects:
   - generated TypeScript types from the API's OpenAPI schema, with a CI drift check
   - axe accessibility checks in Playwright
   - Superforms validation for forms (only where forms exist, i.e. with examples)
   - dark-mode toggle
   - error pages
   - nginx security headers
   - Trivy scans in CI and locally
   - committed lockfiles (`uv.lock`, `bun.lock`), enforced in CI and Docker builds
   - coverage thresholds
   - a Nix flake (plus direnv `.envrc`)
   - editor settings: `.editorconfig`, Emacs `.dir-locals.el`, VS Code recommendations
3. **Template-repo housekeeping**: commitizen `gpg_sign = true` so `cz bump` creates signed tags
   in one step (the owner's git config has `tag.gpgsign = true`, which made the tag step fail
   during the v1.1.0 release); a Nix flake for developing the template itself.

## Non-goals (this round)

- Authentication on/off switch (approach B). Planned as the next, separate project.
- New services such as Redis, background workers, or S3 storage.
- TLS termination or certificate automation. Nginx keeps listening on port 80; TLS is assumed to
  be terminated in front of it. Documented, not built.
- Browser-side (RUM) tracing. Tracing covers the SvelteKit server and the API.
- Dependency-update bots. The owner declined Renovate. (Note for the owner: Renovate and
  Dependabot are both free; this can be revisited.)
- Kubernetes/Helm, Playwright browsers inside the Nix shell on NixOS.

## Anti-goals (failure even if it "works")

- Weakening the Content-Security-Policy (no `'unsafe-inline'` scripts, no dropping nonces) to
  make a feature work.
- A switch combination whose generated project fails its own CI, lint, type check or deptry
  (e.g. a dependency left behind when its feature is switched off).
- Switched-off features leaving traces: dead imports, unused dependencies, empty routes,
  README sections describing absent features.
- Jinja noise that makes the template's Svelte/Python files hard to read and maintain. Prefer
  whole-file inclusion/exclusion over many inline `{% if %}` blocks.

## Constraints

- Copier 9.x; `_subdirectory: template`. Python 3.11–3.14 must all keep working (ty runs with the
  chosen version; `from __future__ import annotations` where Litestar's string aliases need it).
- SvelteKit 3 with config in `vite.config.ts` (no `svelte.config.js`); Svelte 5 runes;
  TypeScript stays on 6 (SvelteKit needs the TS 6 compiler API).
- Template Python sources are `.py.jinja`; they must render to ruff-formatted, ruff-clean,
  ty-clean code. Frontend files must render Prettier- and ESLint-clean.
- Existing gates stay: ruff (explicit rule set), ty, deptry (`src tests migrations`), pytest
  with testcontainers, svelte-check, Prettier, ESLint, vitest, Playwright, `uv audit`,
  `bun audit`.
- The generation test suite (`uv run pytest` at the repo root) needs Docker, uv and bun, and must
  stay runnable locally on macOS.

## Upgrades and versioning (owner decisions)

- **`copier update` must keep working** for projects generated from v1.1.0. On update, Copier
  asks the three new questions (with `--defaults`, defaults apply, so tracing turns on).
  Update tasks also run, so existing projects gain lockfiles.
- **Changing a switch on an existing project is not supported** and is documented as such
  (e.g. turning `include_examples` off later would delete a migration existing databases
  reference). The exclusion mechanism only has to be correct for a fixed set of answers.
- **Release as 2.0.0.** Lockfiles become mandatory in Docker builds and tracing is on by
  default for updated projects, so the release is marked breaking (a `BREAKING CHANGE:` footer
  on the relevant commit so `cz bump` picks a major version).
- The Dockerfiles drop their no-lockfile fallback; the existing generation test
  `test_backend_image_builds_without_lockfile` is replaced by one that builds with the lockfile.

## Approaches considered (switch scope)

- **A — three switches (chosen):** `include_examples`, `opentelemetry`, `i18n`. Small test
  matrix; everything cheap is always on.
- **B — A plus authentication on/off:** most valuable for public users with their own auth, but
  forks login routes, cookies, guards, the realm file and tests. Deferred to its own project.
- **C — A/B plus new services (Redis, S3):** new features rather than switches; later round.

## Design

### 1. Switch mechanics

- New questions in `copier.yml` after `domain`:
  - `include_examples` — "Include the sample items + dashboard feature?" default `true`.
  - `opentelemetry` — "Add OpenTelemetry tracing (Jaeger in dev)?" default `true`.
  - `i18n` — "Add translations with Paraglide?" default `false`.
  - `i18n_locales` — shown only when `i18n`; comma-separated, first is the base locale;
    default `"en,de"`. Validated: non-empty, BCP-47-looking codes.
- Exclusion uses Copier's templated `_exclude` patterns or conditional file/dir names
  (builder's choice), so whole files/directories disappear when a switch is off. Inline
  `{% if %}` only at real seams: `app.py` route/plugin registration, `pyproject.toml` and
  `package.json` dependencies, compose services, layout nav, README sections, CI steps.
- `include_examples = false` removes: `domain/items`, `domain/dashboard`, their tests, the
  initial Alembic migration that creates `item` (leaving an empty `versions/` with `.gitkeep`),
  frontend `items` and `dashboard` routes and components (`ItemList`, `dashboard/*`) and their
  tests, the full-stack e2e steps that use them, and the landing page's dashboard/items links
  and copy. What remains: health, db-check, `/api/me`, Keycloak login/logout, landing page,
  layout, error pages, dark mode, and (if on) i18n and tracing.

### 2. Generated API types (always on)

- Export the schema without a running server: `litestar schema openapi --output <file>` via
  the backend CLI (`LITESTAR_APP=<pkg>.app:app`). It must not need a database or Keycloak at
  import time (verify; adjust app construction if needed).
- Generate `frontend/src/lib/api/schema.d.ts` with `openapi-typescript`; commit it.
- **Delivery (builder's call, flagged to the owner):** the template ships the file
  pre-generated (one variant per `include_examples` value); the template's generation tests
  regenerate it and fail if it's stale, so the template keeps it current. Generating it during
  `copier copy` was rejected: it needs a full `uv sync` + `bun install` on every generation.
  Accepted risk: a newer tool version could make a new project's drift check flag the file;
  the CI message says to run `just gen-api`.
- Frontend uses `openapi-fetch` (`createClient<paths>`) built per request around SvelteKit's
  `event.fetch`, so the existing `handleFetch` (auth header, internal URL rewrite, request id)
  keeps working. Replace the hand-written `DashboardSummary` interface and untyped `fetch`
  calls in `+page.server.ts` files.
- Task: `just gen-api` / `make gen-api` (export + generate + Prettier on the output).
- CI drift check: a job with both uv and bun regenerates and runs `git diff --exit-code` on the
  generated file. Generation tests assert the committed file matches a fresh generation.
- With `include_examples = false` the schema still exists (health, db-check, me) so the
  mechanism stays wired up and demonstrated.

### 3. OpenTelemetry (switch, default on)

- Backend: `litestar[opentelemetry]` plugin, OTLP/HTTP exporter, SQLAlchemy instrumentation.
  Configured from standard `OTEL_*` env vars (`OTEL_SERVICE_NAME`,
  `OTEL_EXPORTER_OTLP_ENDPOINT`, …). **Tracing is inert unless `OTEL_EXPORTER_OTLP_ENDPOINT` is
  set**, so tests and CI need no collector.
- Correlate with existing logging: add `trace_id` to log records next to the existing
  `request_id` (the request-id middleware and nginx `$request_id` stay as they are).
- Frontend: SvelteKit server tracing (SvelteKit's built-in OpenTelemetry support with an
  `instrumentation.server.ts`; if unavailable in this SvelteKit version, the Node OTel SDK with
  HTTP/fetch auto-instrumentation). Outgoing API calls carry `traceparent`, so one trace spans
  SvelteKit → API → Postgres.
- Dev `compose.yaml`: `jaeger` service (Jaeger v2 all-in-one), UI on host port 16686, OTLP
  endpoint wired into `api` and `web`. Prod `compose.prod.yaml`: no collector; endpoint left to
  env, documented in README and `.env.example`.
- Prometheus metrics and request logging are existing baseline and stay regardless of the
  switch.
- Switch off: no OTel dependencies, code, env vars, Jaeger service or README section.

### 4. Frontend

- **Error pages (always):** root `src/routes/+error.svelte` (status, message, link home; styled
  with existing tokens) and `src/error.html` for errors before the app can render.
- **Dark mode (always):** header toggle with light/dark/system, persisted, no flash of the wrong
  theme. The pre-paint theme script must run under the existing CSP: use an inline script in
  `app.html` with `nonce="%sveltekit.nonce%"` (SvelteKit supports this), or a library only if it
  supports a nonce. Never add `'unsafe-inline'`.
- **axe (always):** `@axe-core/playwright`. Smoke e2e (`home.e2e.ts`) and full-stack e2e scan
  every page they visit (landing, error page, and with examples: dashboard, items) in both
  light and dark mode, failing on `serious` and `critical` violations. Fix any violations found
  in the existing pages.
- **Superforms (with examples):** `sveltekit-superforms` with Zod 4 for the items create form:
  server-side validation in the action, field errors shown inline, progressive enhancement.
  Zod schema mirrors the API's `ItemCreate` constraints. Not installed when examples are off.
- **Paraglide (switch, default off):** `@inlang/paraglide-js` with its SvelteKit integration.
  Locale strategy: cookie → `Accept-Language` → base locale; **no URL prefixes**, so existing
  routes, login `returnTo` redirects and e2e paths don't change. `messages/<locale>.json` for
  each configured locale, all user-facing strings in layout, landing, error page and (with
  examples) dashboard/items via `m.*()`, a locale switcher in the header, `<html lang>` set per
  request. Non-base locales get real translations for `de`; other codes get base-locale copies
  marked for translation. To avoid two copies of every page, i18n-on and i18n-off variants of
  the same `.svelte` file are acceptable only if inline conditionals would be noisier;
  builder's judgment against the anti-goal.

### 5. Security and CI (always on)

- **Nginx headers:** add `Strict-Transport-Security` (`max-age=63072000; includeSubDomains`,
  harmless over plain HTTP), `Permissions-Policy` (deny camera/mic/geolocation/etc.),
  `Cross-Origin-Opener-Policy: same-origin`, `Cross-Origin-Resource-Policy: same-origin`,
  `server_tokens off`. The `/api/` location also gets
  `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`. The `/auth/` location
  keeps Keycloak's own headers. SvelteKit's CSP stays authoritative for pages. A deploy test
  asserts the headers via the existing e2e stack.
- **Trivy (owner decision: strict):** in generated CI, after images build,
  `aquasecurity/trivy-action` scans the `api` and `web` images and fails the job only on
  `HIGH,CRITICAL` findings that have a fix (`ignore-unfixed: true`); a rebuild normally picks
  the fix up. It also runs a config scan (Dockerfiles, compose). Changing base images is out of
  scope. The template's own generation suite only asserts the scan steps exist; it does not scan
  images (results would vary day to day). Locally: `just scan` / `make scan` running the official
  `aquasec/trivy` image via Docker, so no install is needed. `.trivyignore` file present, empty,
  with a comment on how to use it.
- **Lockfiles:** Copier tasks always run `uv lock` (backend) and `bun install --lockfile-only`
  (frontend) after generation — not only when `bootstrap` is set. Generation therefore needs
  network access; documented in the README. CI uses `uv sync --locked` and
  `bun install --frozen-lockfile`; Dockerfiles drop their `|| bun install` / `uv.lock*`
  fallbacks and require the lockfiles.
- **Coverage:** backend `[tool.coverage.report] fail_under = 90` (currently 97%; must also hold
  with examples off). Frontend: `@vitest/coverage-v8` with thresholds set at the measured level
  rounded down to the nearest 5, minimum 70; `test:unit` runs with coverage in CI.

### 6. Environment and editor (always on)

- **Nix flake (generated project):** `flake.nix` with a `devShells.default` providing the
  chosen Python version, uv, bun, just, trivy and git, for Linux and macOS. `.envrc` with
  `use flake` for direnv users. Docker itself is not provided by Nix. Playwright browsers are
  out of scope on NixOS (documented).
- **Nix flake (template repo):** same idea for template development (Python 3.14, uv, bun, just).
- **Editor settings:** `.editorconfig` matching Prettier (tabs) for frontend files and ruff
  (4 spaces) for Python, 2 spaces for YAML/JSON configs. `.dir-locals.el` configuring lsp-mode
  to use ty (`uv run ty server` from `backend/`) and disabling pyright/pylsp for the project;
  equivalent eglot setting. `.vscode/extensions.json` recommending ty, Ruff, Svelte, ESLint,
  Prettier, Tailwind; minimal `.vscode/settings.json` (format on save, ty as Python language
  server).

### 7. Testing the template

- Structural tests per switch (files present/absent, no leftover references, deps present/absent).
- Full gates (backend: ruff, format, ty, deptry, pytest; frontend: check, lint, unit with
  coverage, build; API-type drift) for at least two combinations: defaults, and minimal
  (`include_examples=false, opentelemetry=false, i18n=false`); plus one with `i18n=true`.
- Existing Docker-based deploy tests keep running for the default combination, extended with
  the security-header assertions.

## Order of work

Each step lands as its own commit(s) with the generation suite green:

1. Switch mechanics + `include_examples` (the biggest restructuring; later features build on it).
2. Security and CI: lockfiles, coverage, nginx headers, Trivy.
3. Generated API types.
4. OpenTelemetry switch.
5. Frontend: error pages, dark mode, axe, Superforms, then Paraglide switch.
6. Environment and editor settings; commitizen `gpg_sign`; template-repo flake.
7. README/CHANGELOG updates, then a release via `cz bump`.

## Left to the builder

- `_exclude` patterns vs conditional filenames for switches.
- Exact Jaeger image tag, OTel package versions, nixpkgs pin.
- How to split i18n-on/off page variants, within the anti-goal on Jinja noise.
- Exact frontend coverage thresholds (by the rule above).
- Wording of new Copier help texts and README sections.
