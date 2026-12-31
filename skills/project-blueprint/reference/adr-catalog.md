# Reusable architectural decisions

| Decision | Why |
|---|---|
| routes -> services -> repositories -> models, DTO on each boundary | Replaceable layers; one place for SQL; testable services |
| One DTO file per endpoint, response = union with MessageResponse/ErrorResponse | Contract readable in one place; every error path is typed |
| Frontend mirrors backend DTOs | Compile-time drift detection |
| Server calls only in `api/`, no try/catch there | One place for transport; interceptor owns errors and toasts |
| Mock switch inside each api function, dev-only | Frontend work without a backend; mocks cannot ship to production |
| Mock typed with the DTO | Mock drift breaks the build |
| 5xx-only mock fallback (dev) | Keeps UI work moving; 4xx stays visible |
| Role folders + `shared/` | Clear ownership; no duplicate code across roles |
| Tests for every permission rule with refused case | Escaped authorization bugs were the costliest |
| Fixtures (small, removed) + bulk layer (on demand) | Fast tests, realistic demos |
| Validator: top-down, horizontal, bottom-up, residue check | Proves create, use and delete across all roles |
| Scoped tests while iterating, full gate once per batch | Fast loop, honest final check |
| Dockerfile per module, compose files in root, server.Dockerfile only where the server image differs (frontend builds a bundle; backend reuses its Dockerfile) | Each module owns its image; compose decides dev (bind mounts, reload) versus server |
| Compose carries no env values except container-name hosts; IPs, full URLs and secrets stay in env files | Secrets stay in gitignored env files; Docker DNS names are safe to pin |
| `.env*` ignored, `*.example` committed | Secrets never in git |
| `post-receive` rehearses on staging; production deploy is manual | A push can never break production |
| Module README + numbered guides | New people (and agents) find rules where the code is |
| Theme as palette + context + toggle | One place for colors; light/dark/system |
| Soft delete + audit for destructive actions | Recoverable, accountable |
| Errors logged once, by one global handler | No duplicate noise |
| Spec-Kit before any code (EGM for large blast radius) | Approved spec first |
| `models/` is the only schema source; only the startup `migrate` module runs DDL; only repositories query | Fresh and upgraded databases cannot drift |
