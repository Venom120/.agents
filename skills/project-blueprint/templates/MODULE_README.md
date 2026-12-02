# <Module name>

**Purpose:** one sentence.

## Layout
| Folder | What lives here | May import |
|---|---|---|
| `routes/` | HTTP only: parse, call a service, return a DTO | services, dto |
| `services/` | Business rules; docstring = what / who / permissions | repositories, dto |
| `repositories/` | The only code that touches the database | models, dto |
| `dto/` | One file per endpoint: request + response union | nothing |

## Run
```
<dev command>
```

## Rules for this module
- <module-specific rule>

## Tests
- Scoped: `<command for touched files>`
- Full suite: only once per batch, alone.

## Related
- Guide: `docs/guides/NN-<flow>.md`
