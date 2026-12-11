# CAIN_AUTONOMOUS_PRIMITIVE_INVENTOR

Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

A bounded, fail-closed primitive inventor. It analyses observable I/O pairs,
forms a capability hypothesis, synthesises candidates inside two new skeletons
(`DUAL_SCAN`, `GENERIC_PIPE`), refutes candidates on train/val/adversarial
counterexamples, and admits only what passes the untouched test split.

Run:

```
python3 -m cain.rsi42.run_inventor
```

Measured result (seed 424242):

- 10 target tasks analysed
- 13 verified candidate instances found
- 3 canonical primitives admitted to the trusted registry
- 2 genuinely new useful schemas (`DUAL_SCAN`, `GENERIC_PIPE`)
- 1 proposal rejected as redundant (`FIXPOINT_DIST`)
- 1 previously unreachable task unlocked (`alg_poly_drawdown`, pipeline hash
  `8ad57a759f4ce12a`)

It is **not** an open-ended program synthesiser. It does not read task names or
ground-truth functions.
