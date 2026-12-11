# CAIN_SECOND_ORDER_RSI_ANALYSIS

Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

## Preregistered confirmatory test

Operational definition: empty-library, no-registry process capability on fresh
tier-3/4 probe tasks. Object knowledge cannot explain the score.

### Salt A

| Arm | Final process solve | Trajectory (gens) |
|---|---|---|
| FROZEN | 0.715 | [0.713, 0.725, 0.7, 0.713, 0.681, 0.756, 0.769, 0.719] |
| RANDOM | 0.653 | [0.713, 0.725, 0.662, 0.675, 0.6, 0.669, 0.656, 0.619] |
| RECURSIVE | 0.733 | [0.713, 0.725, 0.694, 0.7, 0.669, 0.744, 0.75, 0.744] |
| SINGLE | 0.722 | [0.713, 0.725, 0.694, 0.706, 0.675, 0.756, 0.738, 0.719] |
- RECURSIVE - FROZEN: +0.0175 (95% CI [-0.003, 0.038])
- RECURSIVE - SINGLE: +0.01 (95% CI [-0.0109, 0.0309])
- RECURSIVE - RANDOM: +0.08 (95% CI [0.0058, 0.1542])
- RECURSIVE meta adoptions across all seeds: **22**

### Salt B

| Arm | Final process solve | Trajectory (gens) |
|---|---|---|
| FROZEN | 0.725 | [0.713, 0.738, 0.744, 0.731, 0.762, 0.681, 0.787, 0.725] |
| RANDOM | 0.665 | [0.713, 0.738, 0.713, 0.731, 0.731, 0.656, 0.713, 0.65] |
| RECURSIVE | 0.745 | [0.713, 0.744, 0.738, 0.725, 0.775, 0.7, 0.756, 0.719] |
| SINGLE | 0.725 | [0.719, 0.738, 0.731, 0.7, 0.756, 0.669, 0.756, 0.713] |
- RECURSIVE - FROZEN: +0.02 (95% CI [-0.0033, 0.0433])
- RECURSIVE - SINGLE: +0.02 (95% CI [-0.0078, 0.0478])
- RECURSIVE - RANDOM: +0.08 (95% CI [0.0123, 0.1477])
- RECURSIVE meta adoptions across all seeds: **24**

### Interpretation

The confirmatory test is intentionally narrow. If the probe is saturated, or if
the meta search finds no admissible improvement, the result is NOT_SUPPORTED.
That is a ceiling/headroom finding, not proof that second-order improvement is
impossible. Object-level gains are not accepted as RSI evidence.

## Exploratory test from a weak base (development seeds only)

Base process has no invention, no failure guidance, no registry. An automated
meta-search may discover those mechanisms. This is exploratory and is NOT part
of the confirmatory decision.

| Arm | Final process solve | Trajectory |
|---|---|---|
| FROZEN_WEAK | 0.558 | [0.55, 0.55, 0.583, 0.683, 0.667, 0.6, 0.75, 0.567] |
| RECURSIVE_WEAK | 0.575 | [0.55, 0.55, 0.583, 0.7, 0.683, 0.6, 0.75, 0.567] |
| SINGLE_WEAK | 0.558 | [0.55, 0.55, 0.583, 0.683, 0.683, 0.6, 0.75, 0.567] |
- RECURSIVE_WEAK - FROZEN_WEAK: +0.0167 (95% CI [-0.0182, 0.0515])
- SINGLE_WEAK - FROZEN_WEAK: +0.0 (95% CI [0.0, 0.0])

If an adoption exists, the record of which lever was adopted is in the
`rows[*].rows[*].meta` fields of `RSI_FROM_WEAK_EXPLORATORY.json`.

