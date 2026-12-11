# CAIN_REPRODUCTION_PACKAGE

Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

## Environment

- Python: 3.14.4
- Platform: Linux-7.0.0-44-generic-x86_64-with-glibc2.43
- CPU count: 8
- Git commit: 2993e618f3e1acb09ab38313cc893e5ae04193f4

## Verify (fast, no experiments)

```
python3 -I cain/hda/verify_hda1_offline.py artifacts/hda
python3 -m cain.rsi42.verify_prereg
python3 CAIN42_RSI_2026-12-12/CAIN_REPRODUCTION_PACKAGE/verify_all.py
```

## Reproduce

```
python3 -m cain.rsi42.run_frontier
python3 -m cain.rsi42.run_inventor
python3 -m cain.rsi42.run_experiment --set confirmA --seeds CAIN42_RSI_2026-12-12/seeds_v2_A.txt   --arms HUMAN,AI_SG,V2_FULL,V2_NO_INVENT,V2_NO_REGISTRY,V2_NO_ADAPT,RANDOM   --out CONFIRM_V2_A --workers 16
python3 -m cain.rsi42.run_experiment --set confirmB --seeds CAIN42_RSI_2026-12-12/seeds_v2_B.txt   --arms HUMAN,AI_SG,V2_FULL,V2_NO_INVENT,V2_NO_REGISTRY,V2_NO_ADAPT,RANDOM   --out CONFIRM_V2_B --workers 16
```

The confirmatory runner refuses to start unless the preregistration verifies.
Every seed is listed in `seeds_v2_A.txt` / `seeds_v2_B.txt`.
