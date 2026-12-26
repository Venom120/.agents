---
name: rebuild-combos
description: Rebuild and validate the six My-Agents OmniRoute model combos from current model and provider exports. Use when asked to rebuild, refresh, or run `/rebuild-combos`.
---

# Rebuild OmniRoute Combos

Rebuild the `COMBOS` variable in the My-Agents repository from the latest
OmniRoute CSV exports, then validate the selected models and combo strategies.

## Required workflow

1. Locate the `~/.agents` checkout and find:
   - `omniroute-setup/README.md`
   - `omniroute-setup/INSTRUCTIONS.md`
   - `omniroute-setup/omniroute_free_combos.py`
   - `omniroute-setup/omniroute_models.csv`
   - `omniroute-setup/omniroute_providers.csv`
2. Read the README, instructions, complete combo builder, and both CSV files
   before editing.
3. Follow `INSTRUCTIONS.md` exactly:
   - `working=true` is eligible.
   - `failure_reason=quota_exceeded` or `rate_limited` is eligible as a
     fallback after working models.
   - Every other failure is ineligible.
   - Preserve exact CSV model IDs.
   - Keep the six locked combo names and their existing strategies.
   - Require confirmed vision support for `free-vision`.
   - Keep `free-coding-fast` as `round-robin`.
4. Rebuild only the `COMBOS` variable in
   `omniroute-setup/omniroute_free_combos.py`. Do not change combo names,
   worker mappings, HTTP behavior, or unrelated configuration.
5. Put working models before quota/rate-limited fallbacks and avoid duplicate
   aliases within a combo.
6. Validate every selected ID against the CSV and report:
   - health counts and eligible count,
   - final count per combo,
   - excluded or unverified models,
   - retained quota/rate-limited fallbacks,
   - duplicate IDs and strategy/worker validation.
7. Run Python syntax validation and the builder's existing validation if the
   required OmniRoute environment is available. Do not claim the remote
   combos were applied unless the builder was actually run successfully.

If the CSVs are missing, health fields are ambiguous, or the `~/.agents`
checkout cannot be located, stop and report the exact blocker instead of
guessing. Never commit generated exports or credentials.
