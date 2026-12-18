# WP5 Ryu 4.34 Batched Proxy Latency Benchmark

This benchmark uses real OpenFlow 1.3 sessions against Ryu at `127.0.0.1:16653` for both arms.
The proxy arm traverses the actual DiffController `OpenFlowProxy.proxy` pass-through path.

## Design

- Independent batches: `20`
- Measured samples per arm per batch: `120`
- Excluded warm-up samples per arm per batch: `20`
- AB/BA counts: `{'direct-then-proxy': 10, 'proxy-then-direct': 10}`
- Order seed: `20260804`
- Paired bootstrap: `10000` resamples, seed `20260805`

## Controller provenance

- Controller: `Ryu 4.34`
- Container: `diffcontroller-controllers-ryu-1` (`0b59df14bcbe5984a37103dccf5aef727942d5c647bdf40d096c9049aa42a90c`)
- Image ID/content digest: `sha256:515a29e9f910e0c5c3eee32e659c0cab08fbb74f4df33ca7601bd85b6da3e43d`
- Registry RepoDigests: `[]`
- Runtime package version command output: `4.34`

## Aggregate RTT (descriptive only)

| Arm | n | mean ms | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|---:|
| direct | 2400 | 0.220033 | 0.188222 | 0.404922 | 0.585409 |
| proxy | 2400 | 11.127404 | 11.049712 | 11.435933 | 11.879687 |

## Paired batch-level proxy overhead

The estimand is the mean across batch-specific `(proxy percentile - direct percentile)` deltas.
Whole paired batches, not individual RTT samples, are bootstrap-resampled.

| Metric | Delta ms | Paired bootstrap 95% CI ms | Positive / negative batches |
|---|---:|---:|---:|
| p50 | 10.859186 | [10.836895, 10.882278] | 20 / 0 |
| p95 | 11.041872 | [10.987355, 11.102372] | 20 / 0 |
| p99 | 13.347586 | [11.120030, 16.825288] | 20 / 0 |

## Limitations

- Single local host and one pinned local Ryu 4.34 image.
- Arms are sequential within batch, with balanced seeded AB/BA order.
- RTT includes Ryu echo processing; the paired delta estimates incremental proxy-path overhead under this load.
