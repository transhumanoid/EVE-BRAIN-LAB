# Trained bipolar v1-stable networks (tag v1.2)

Built by `core/train_model.py` with the **unmodified** `core/bipolar_v1_stable.py` (blob 9ba4008c): orthogonal (Hadamard) patterns, seed 7, `W = Pᵀ P / m` with zero diagonal.

| File | Format | Bytes | SHA-256 |
|---|---|---|---|
| `bipolar_v1_stable_64n.npz` | numpy `np.savez` (uncompressed) | 36,776 | `ffb2984f63e0909a582a173a6572302dbd45dfa01a96f677e26f6abe9f2fc526` |
| `bipolar_v1_stable_64n.json` | JSON sidecar `eve-bipolar-weights/1` | 11,250 | `059a8a3f479868eb495bdf004da3b166114e29cea00c81d5ead3370b6c390789` |
| `bipolar_v1_stable_256n.npz` | numpy `np.savez` (uncompressed) | 532,904 | `06f532f662b2e614b43e280de94b2fa30993fd5e4745e226d426eb07e57005ba` |
| `bipolar_v1_stable_256n.json` | JSON sidecar `eve-bipolar-weights/1` | 174,581 | `6e2034dd0f30038f3922038e9c7d3f56c47eca8cbae74c79d55d48cb66154f25` |
| `bipolar_v1_stable_256n_slim.json` | slim JSON `eve-bipolar-weights-slim/1` | 45,104 | `bb22e2e6cfd99199113c40e3f660fe40657dbb4ceaad74ee6c6cc3e4e6051c31` |

| Network | n | m | w_sha256 (W as float64, C order; same convention as the API `/train` hash) | Self-check (clean / noisy 15%) |
|---|---|---|---|---|
| 64n | 64 | 8 | `08410f084555664170e0eea91560e4617dc5e78ed7be7d55783c8f4197886bed` | 1.000 / 1.000 |
| 256n | 256 | 20 | `a4616bc78e21da2bcaef8d4ef4951c96f0ad2fead0b848bc1eb054b449b17344` | 1.000 / 1.000 |

## Formats

- **npz** keys: `W` (n×n float64), `patterns` (m×n int8, ±1), `n`, `m`, `mode`, `seed`, `version`, `format`, `w_sha256`, `created` (AEDT), `selfcheck_clean`, `selfcheck_noisy`. Load with `np.load(path)`. No pickle is needed.
- **JSON sidecar**: the same metadata plus `patterns` (rows of ±1) and the exact weights as integers: `W = W_numerators / W_denominator`, where `W_numerators` is the row-major n×n list of PᵀP with zero diagonal and `W_denominator = m`.
- **Slim JSON**: `numerators_b64` holds the PᵀP numerators for the upper triangle only (i<j, row-major) as little-endian int8 (int16 if m > 127), base64. `patterns_b64` holds `np.packbits(P > 0)`. Dequantisation: `W[i][j] = W[j][i] = num / W_denominator`, diagonal 0. This is **exactly lossless**: it reproduces v1's float64 W bit for bit (max |ΔW| = 0, same w_sha256).

## Use

```bash
python3 core/infer.py info
python3 core/infer.py recall --k 3 --noise 0.15 --seed 1
python3 core/infer.py --model models/bipolar_v1_stable_256n_slim.json recall --k 5 --noise 0.2
```

Raw URLs for tag v1.2: `https://raw.githubusercontent.com/transhumanoid/EVE-BRAIN-LAB/v1.2/models/<file>`
