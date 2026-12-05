# Data flow

The default flow the target diagram starts from.

```
Backend
  DB <-> Repository <-(DTO)-> Service <-(DTO)-> Routes
                                                  ^
                                                  | DTO (request + response in one file)
                                                  v
Frontend
  Page -> Components
  Page -> api function <-(DTO)-> backend routes   (real)
                       <-(DTO)-> mock.ts          (when USE_MOCK_DATA, or 5xx fallback in dev)
```

Rules on the arrows:
- A solid DTO arrow means that boundary passes DTOs only, never models or raw rows.
- Arrows are the only allowed dependencies. A missing arrow is forbidden (a service must not reach the DB, a page must not reach the HTTP client).
- Two-way arrows are request/response pairs; one-way arrows are pure dependencies (page -> components).

The target diagram in `blueprint.md` starts from this. The user comments on it in Plannotator until it has the shape they want, and the blueprint plan converts the codebase to match.
