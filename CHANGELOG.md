## v2.1.3 (2026-12-03)

### Fix

- make .envrc work without Nix and drop .vscode from generated projects

## v2.1.2 (2026-12-03)

### Fix

- stage generated files so Nix flakes can see flake.nix

## v2.1.1 (2026-12-03)

### Fix

- stop make/just dev and up when Docker cannot see the backend

## v2.1.0 (2026-12-03)

### Feat

- default to Python 3.15 and move template tooling to 3.15

### Fix

- validate project name, slug and package name before generation

## v2.0.0 (2026-12-03)

### BREAKING CHANGE

- generated projects now require committed uv.lock and bun.lock; Docker builds fail without them.

### Feat

- add Nix flake, direnv and editor settings
- add optional Paraglide translations
- validate the items form with Superforms and Zod
- add a light/dark/system theme toggle
- add error pages
- trace SvelteKit server requests and add Jaeger to the dev stack
- add OpenTelemetry tracing to the API
- generate typed API client from the OpenAPI schema
- scan images and config with Trivy
- add security headers to the nginx config
- enforce backend and frontend coverage thresholds
- generate and enforce lockfiles in generated projects
- add include_examples, opentelemetry and i18n copier switches

### Fix

- freeze e2e installs, anchor result ignore, rename Trivy config step, correct telemetry docstring
- keep example files in updates from pre-switch releases
- keep Paraglide out of projects without i18n
- pin @axe-core/playwright to ^4.14.1
- restore OpenTelemetry pins and README spacing
- propagate trace context from SvelteKit to the API
- drop setuptools and wheel from the backend runtime image
- harden runtime images (apt upgrade, drop unused package managers)

### Refactor

- group example message keys in one guarded block per file

## v1.1.0 (2026-12-02)

### Feat

- add ESLint, Prettier and dependency audits to the generated project

### Fix

- reconcile lint markers with the explicit ruff rule set
- playwright chromium installation

## v1.0.0 (2026-10-28)

- initial commit
