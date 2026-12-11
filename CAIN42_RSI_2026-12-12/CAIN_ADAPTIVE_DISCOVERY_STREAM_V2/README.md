# CAIN_ADAPTIVE_DISCOVERY_STREAM_V2

Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

Staged discovery stream:

1. budget-filled main stream (strongest HDA-1 mechanism)
2. failure-guided mutation around near misses
3. inventor-proposed extended-grammar candidates / inherited registry primitives

All phases share one operation budget. Admission is strict: a candidate whose
untouched test fails is never appended to the trusted library.

Run a compute-matched comparison:

```
python3 -m cain.rsi42.run_experiment --set dev --n 12 --out DEV_RESULTS --workers 16
```

Primary confirmatory result is in `../CAIN_SECOND_ORDER_RSI_RESULTS.json`.
