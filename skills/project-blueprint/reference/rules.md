# Blueprint rules (generic, capability-gated)

These rules describe structure and behaviour, not a stack or mandatory architecture. Names such as `routes/`, `services/`, `src/api/`, `.env` or `Dockerfile` are defaults: use the project's own equivalents. **Always check capabilities first:** if a project has no backend server, no API calls, no RBAC/roles, or no Docker/self-hosted gateway (e.g. it deploys statically on Netlify/Vercel/Cloudflare), every rule depending on that missing capability is `N/A` and must not be flagged as missing.

## 1. Backend layering
- Flow: `routes -> services -> repositories -> models`. One direction only; no circular imports.
- Only repositories touch the database. Services never write SQL or call the session.
- A DTO sits on each boundary: repository <-> service, service <-> route. Models never leave the repository.
- Services are named by functionality, not by role. Every service function has a docstring: what / who / required permissions.

## 2. DTOs
- One file per endpoint: `dto/<domain>/<Endpoint>.<ext>` holds the request AND the response of that endpoint.
- Every endpoint response is a union: `type XResponse = XOk | MessageResponse | ErrorResponse`.
  `MessageResponse` (`{detail}`) and `ErrorResponse` live once at the dto root and are never redefined.
- Frontend DTOs mirror the backend exactly (same field names, same casing), with a header comment naming the backend DTO.
- Enums: const objects, same values as the backend.

## 3. RBAC and shared folders
- If the app has roles: `routes/<role>/`, `api/<role>/`, `pages/<role>/`. Anything used by two or more roles goes to `shared/` at the same level.
- Authorization lives in one helper (`require_roles`, `require_perms`), never inline in a route.
- Every "who may see or do X" rule gets a test while built: the refused case and each role/permission combination.

## 4. Frontend
- Server calls only in `src/api/`. Pages and components never import the HTTP client.
- An api function is `async function name(...)`, returns the DTO, has no try/catch and no toast. A comment states verb + path.
- A page = data fetching + layout. Visual pieces are components under `components/<area>/`. Aim for pages under ~200 lines; extract a component when a block repeats or has its own state.
- URL holds list state (filters, page). Shared state only in contexts when truly shared.

## 5. Mock switch (see templates/api/)
- `USE_MOCK_DATA` comes from an env var (`VITE_USE_MOCK_DATA`), development builds only: a production bundle can never read mock data.
- Each api function: `if (USE_MOCK_DATA) return mockX(...)`, else call the server.
- Optional fallback: when the server answers 5xx and `VITE_MOCK_FALLBACK=true` (development only), use the mock and log a visible console warning. Never fall back on 4xx; that hides real validation and permission errors.
- `mock/<domain>.ts` returns data in the same shape as the DTO (the mock is typed with the DTO, so drift fails the build).

## 6. Mock data on the backend
- Two layers: small fixtures (tests, always fast, removed after the run) and a bulk/demo layer (realistic volume, loaded on demand).
- One seed source of truth; tests count only their fixture ids, never whole tables.

## 7. Tests and validation
See `validate-and-tests.md`: scoped tests while iterating, full suite once per batch, validator top-down -> horizontal -> bottom-up.

## 8. Theme (see templates/theme/)
- `styles.ts`: `lightColors`, `darkColors`, and `createThemedStyles(colors, isDark)` returning style objects.
- `ThemeContext.tsx`: `ThemeProvider` + `useTheme()` -> `{theme, isDark, setTheme, colors}`; modes light/dark/system; persisted in localStorage; writes CSS variables on `<html>`.
- `ThemeToggle.tsx`: dropdown for light/dark/system.
- A screen does `const { colors, isDark } = useTheme(); const styles = createThemedStyles(colors, isDark);`. No hex values in screens.
- Persisting the theme in storage is optional cookie-like storage: check the project's consent rules first.

## 9. Docker, env, deploy
- **Dockerfiles live in each module** (`Backend/Dockerfile`, `Frontend/Dockerfile`, `nginx/Dockerfile`). **Compose files live in the repo root.**
- **`server.Dockerfile` exists only where the server image differs from the local one.** Frontend: local `Dockerfile` runs the dev server (hot reload); `server.Dockerfile` builds the bundle and serves it. Backend: one `Dockerfile` only, because the image is the same; its default `CMD` is the server start.
- **Local vs server is decided by compose, not by the image:**
  - `docker-compose.yml` (dev): bind mounts (`./Backend:/app`), `command:` override with reload, host ports.
  - `docker-compose-server.yml`: no bind mounts, no reload, builds `server.Dockerfile` where it exists, only the gateway publishes a port.
- **Env values come from env files, not from compose.** Every service loads its module's file with `env_file` (`<Module>/.env` for dev, `<Module>/.env.server` for server). Build args are `${VAR}` references resolved with `--env-file <Module>/.env.server`, never literals.
  - **Allowed in compose `environment:`:** only a container / service name used as a host (`DB_HOST: db`, `REDIS_HOST: redis`), so Docker DNS wins over a `localhost` left in the env file.
  - **Never in compose:** an IP address, a full URL (a DB URL such as `postgresql://user:pass@host/db`, an API URL), a password, a key, a token. These live in the env file.
- Each module has `.env.example` and `.env.server.example`. Real `.env*` files are gitignored; only examples are committed. Server env files are created by hand on the server.
- `post-receive` git hook: sync code on push, build; production restart stays a manual, confirmed step. It must not delete server-only env files.
- nginx is the single gateway; security headers in one include file, included again in any `location` that adds a header.

## 10. Docs
- Each module (backend, frontend, each backend folder) has a `README.md`: purpose, layout, how to run, rules specific to it.
- `docs/guides/NN-flow-name.md`: one guide per business flow, indexed in `docs/guides/README.md`.
- Architectural decisions: one ADR per decision (`docs/adr/NNN-title.md`: context, decision, consequence). See `adr-catalog.md`.
- A rule learned from a bug is added to the rules file, after a failing test.
