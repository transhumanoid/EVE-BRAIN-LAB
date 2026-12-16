# Eve Brain Lab — capture journal (SAMPLE)

Sample generated from measured test runs on models/bipolar_v1_stable_64n.npz (64 nodes, 8 orthogonal patterns, seed 7) with the default thresholds. No personal data.

Append-only log of interesting settled states (lab instrument data only; not a personal journal). Times are AEDT (UTC+11). Format: capture_journal/README.md

### 2026-12-17 02:53:10+11:00 — LOCK

A cue 16% corrupted from pattern 0 locked onto pattern 0 in 2 sweeps; arousal high (0.99), entropy settled to 0.12 bits.

```text
cue     =-=-:---:==--==#
settled #:=-:=-=.=:-===#
arousal [ %#%@%# @        ]
n=64 m=8 core=bipolar v1.2 sweeps=2 div_cue=10 div_nearest=0 (signed 0) match=#0 overlap=1.0 reasons=high_arousal
```

### 2026-12-17 02:53:10+11:00 — LOCK

A cue 30% corrupted from pattern 1 locked onto pattern 1 in 2 sweeps; arousal high (1.00), entropy settled to 0.23 bits.

```text
cue     =---:-#:::.-#---
settled -==-=:#:-::-=::-
arousal [ @##@@#@@        ]
n=64 m=8 core=bipolar v1.2 sweeps=2 div_cue=19 div_nearest=0 (signed 0) match=#1 overlap=1.0 reasons=high_arousal
```

### 2026-12-17 02:53:10+11:00 — SETTLED

A near-random cue (closest pattern 0, 42% different) settled in 3 sweeps into a state 8/64 nodes (13%) from the nearest stored pattern 0; arousal high (1.00), entropy settled to 0.01 bits.

```text
cue     ##.-#-.::=--:-=#
settled =:=:-=--.#--=-##
arousal [ %@@@@% @   +            ]
n=64 m=8 core=bipolar v1.2 sweeps=3 div_cue=27 div_nearest=8 (signed 8) match=#0 overlap=0.75 reasons=non_exact,high_arousal
```

### 2026-12-17 02:53:10+11:00 — SETTLED — NOVEL

> **NOVEL FINDING.** A near-random cue (closest pattern 7, 41% different) settled in 3 sweeps into a state 16/64 nodes (25%) from the nearest stored pattern 7; arousal high (0.99), entropy settled to 0.07 bits. NOVEL: at least 20% of nodes differ from every stored pattern and its mirror (16/64).

```text
cue     =::#--:.:--::==:
settled -::-=:-:-=:-::=-
arousal [ #@@#%@%@*%   %%         ]
n=64 m=8 core=bipolar v1.2 sweeps=3 div_cue=24 div_nearest=16 (signed 16) match=#7 overlap=0.5 reasons=novel,non_exact,high_arousal
```

### 2026-12-17 02:53:10+11:00 — SETTLED

A cue 30% corrupted from pattern 2 settled in 2 sweeps into a state 8/64 nodes (13%) from the nearest stored pattern 2; arousal high (0.99), entropy settled to 0.21 bits.

```text
cue     =.-==-=::=:=-::#
settled -:#==:=--=.:::-=
arousal [ #*@% +@@        ]
n=64 m=8 core=bipolar v1.2 sweeps=2 div_cue=17 div_nearest=8 (signed 8) match=#2 overlap=0.75 reasons=non_exact,high_arousal
```

### 2026-12-17 02:53:10+11:00 — SETTLED

A cue 39% corrupted from pattern 1 settled in 2 sweeps into a state 32/64 nodes (50%) from the nearest stored pattern 0 (the mirror image of pattern 0); arousal high (1.00), entropy settled to 0.18 bits.

```text
cue     -:##-:===-----:=
settled -==#:=-=-::-==:-
arousal [ %@@%@#@         ]
n=64 m=8 core=bipolar v1.2 sweeps=2 div_cue=17 div_nearest=32 (signed 0) match=#0 overlap=0.0 reasons=non_exact,high_arousal
```

### 2026-12-17 02:53:10+11:00 — SETTLED — NOVEL

> **NOVEL FINDING.** A cue 36% corrupted from pattern 1 settled in 3 sweeps into a state 16/64 nodes (25%) from the nearest stored pattern 0; arousal high (1.00), entropy settled to 0.07 bits. NOVEL: at least 20% of nodes differ from every stored pattern and its mirror (16/64).

```text
cue     ==-:---.::----==
settled =-#:--=-:--:#--=
arousal [ % @.#@%@-%*## %         ]
n=64 m=8 core=bipolar v1.2 sweeps=3 div_cue=23 div_nearest=16 (signed 16) match=#0 overlap=0.5 reasons=novel,non_exact,high_arousal
```

### 2026-12-17 02:53:10+11:00 — SETTLED — NOVEL

> **NOVEL FINDING.** A near-random cue (closest pattern 1, 42% different) settled in 2 sweeps into a state 16/64 nodes (25%) from the nearest stored pattern 1; arousal high (1.00), entropy settled to 0.27 bits. NOVEL: at least 20% of nodes differ from every stored pattern and its mirror (16/64).

```text
cue     -#-:=:==::--==#-
settled :--:#.=.=--:-.-:
arousal [ @*%@%%@@        ]
n=64 m=8 core=bipolar v1.2 sweeps=2 div_cue=23 div_nearest=16 (signed 16) match=#1 overlap=0.5 reasons=novel,non_exact,high_arousal
```

