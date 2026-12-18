# WP5 Topology Sensitivity Analysis

This analysis compares four-switch/four-host ring topology runs against
same-seed standard two-switch/four-host full DiffController runs.
Metrics are candidate differential-signal and state-delta proxies, not
confirmed vulnerability counts.

- Planned seed pairs: 10
- Completed seed pairs: 10
- Completed ring runs: 10

## Candidate-signal reproduction

A reproduced signal is the same `candidate=True` semantic cluster in the
same seed's standard and ring runs. This is not a confirmed-vulnerability
reproduction rate.

- Micro reproduction rate: 0.294
- Macro mean reproduction rate: 0.352
- Reproduced/standard cluster occurrences: 45/153
- Unique ring-only newly observed candidate clusters: 9
- Ring-only cluster IDs: `SC-0249e78d1cbbc969`, `SC-03c6edfec15cc471`, `SC-11ffaa0d90322d5d`, `SC-310c4139284b4e2a`, `SC-9f306aa93d445515`, `SC-a252fd09237cbba8`, `SC-ab6c94d0902b2466`, `SC-d032d4adbd73fc36`, `SC-ed71639e9b1b2df6`

## Aggregate completed-pair deltas

| Metric | Standard mean | Ring mean | Mean delta | Median delta | Delta range |
|---|---:|---:|---:|---:|---:|
| differential_cases | 15.300 | 5.500 | -9.800 | -12.000 | -16.000 to -1.000 |
| execution_success_cases | 5.100 | 0.200 | -4.900 | -5.500 | -11.000 to 0.000 |
| unique_state_delta_signatures | 15.500 | 8.200 | -7.300 | -7.000 | -12.000 to -2.000 |
| state_delta_cases | 17.600 | 8.800 | -8.800 | -9.500 | -14.000 to -3.000 |
| duration_seconds | 1592.854 | 1754.755 | 161.901 | 162.786 | 108.309 to 243.029 |
| time_to_first_differential_seconds | 89.200 | 213.100 | 123.900 | 112.000 | 22.000 to 410.000 |
| rest_collection_availability_ratio | 0.987 | 0.913 | -0.075 | -0.062 | -0.167 to -0.035 |
## Exact-strategy candidate-signal recurrence

The same 60 exact strategies occur in both arms of every completed pair.
Using a matched seed-strategy occurrence as the unit, 45/153 standard-topology positive occurrences are also positive in the ring (reproduction rate 29.41%). The ring has 55 positive occurrences, of which 10 (18.18%) are ring-only. These are candidate-signal recurrences and set differences, not confirmed-vulnerability reproduction rates.

| Seed | Std positive | Ring positive | Reproduced | Std-only | Ring-only | Reproduction rate |
|---:|---:|---:|---:|---:|---:|---:|
| 9401 | 18 | 6 | 5 | 13 | 1 | 27.78% |
| 9402 | 18 | 6 | 5 | 13 | 1 | 27.78% |
| 9403 | 19 | 6 | 5 | 14 | 1 | 26.32% |
| 9404 | 23 | 7 | 5 | 18 | 2 | 21.74% |
| 9405 | 22 | 9 | 6 | 16 | 3 | 27.27% |
| 9406 | 19 | 4 | 3 | 16 | 1 | 15.79% |
| 9407 | 11 | 5 | 4 | 7 | 1 | 36.36% |
| 9408 | 5 | 4 | 4 | 1 | 0 | 80.00% |
| 9409 | 9 | 3 | 3 | 6 | 0 | 33.33% |
| 9410 | 9 | 5 | 5 | 4 | 0 | 55.56% |

## Per-seed status and key metrics

| Seed | Standard run | Ring run | Status | Cases std/ring | REST std/ring | Diff delta | State-signature delta | Duration delta s | Note |
|---:|---|---|---|---:|---:|---:|---:|---:|---|
| 9401 | `wp3-formal-full-seed-9401-r2` | `wp5-topology-ring-full-seed-9401-r1` | completed/completed | 60.000/60.000 | 0.986/0.944 | -12.000 | -10.000 | 187.028 |  |
| 9402 | `wp3-formal-full-seed-9402-r1` | `wp5-topology-ring-full-seed-9402-r1` | completed/completed | 60.000/60.000 | 1.000/0.938 | -12.000 | -7.000 | 166.579 |  |
| 9403 | `wp3-formal-full-seed-9403-r1` | `wp5-topology-ring-full-seed-9403-r2` | completed/completed | 60.000/60.000 | 1.000/0.938 | -13.000 | -9.000 | 158.993 |  |
| 9404 | `wp3-formal-full-seed-9404-r1` | `wp5-topology-ring-full-seed-9404-r1` | completed/completed | 60.000/60.000 | 1.000/0.950 | -16.000 | -11.000 | 205.054 |  |
| 9405 | `wp3-formal-full-seed-9405-r1` | `wp5-topology-ring-full-seed-9405-r1` | completed/completed | 60.000/60.000 | 0.989/0.923 | -13.000 | -7.000 | 243.029 |  |
| 9406 | `wp3-formal-full-seed-9406-r1` | `wp5-topology-ring-full-seed-9406-r1` | completed/completed | 60.000/60.000 | 1.000/0.889 | -15.000 | -12.000 | 166.760 |  |
| 9407 | `wp3-formal-full-seed-9407-r1` | `wp5-topology-ring-full-seed-9407-r1` | completed/completed | 60.000/60.000 | 1.000/0.833 | -6.000 | -5.000 | 111.905 |  |
| 9408 | `wp3-formal-full-seed-9408-r1` | `wp5-topology-ring-full-seed-9408-r2` | completed/completed | 60.000/60.000 | 0.962/0.909 | -1.000 | -4.000 | 135.887 |  |
| 9409 | `wp3-formal-full-seed-9409-r1` | `wp5-topology-ring-full-seed-9409-r1` | completed/completed | 60.000/60.000 | 0.966/0.867 | -6.000 | -2.000 | 108.309 |  |
| 9410 | `wp3-formal-full-seed-9410-r1` | `wp5-topology-ring-full-seed-9410-r1` | completed/completed | 60.000/60.000 | 0.973/0.938 | -4.000 | -6.000 | 135.471 |  |

## Per-seed candidate-cluster reproduction

| Seed | Standard clusters | Ring clusters | Reproduced | Rate | Standard-only | Ring-only new |
|---:|---:|---:|---:|---:|---:|---:|
| 9401 | 18 | 6 | 5 | 0.278 | 13 | 1 |
| 9402 | 18 | 6 | 5 | 0.278 | 13 | 1 |
| 9403 | 19 | 6 | 5 | 0.263 | 14 | 1 |
| 9404 | 23 | 7 | 5 | 0.217 | 18 | 2 |
| 9405 | 22 | 9 | 6 | 0.273 | 16 | 3 |
| 9406 | 19 | 4 | 3 | 0.158 | 16 | 1 |
| 9407 | 11 | 5 | 4 | 0.364 | 7 | 1 |
| 9408 | 5 | 4 | 4 | 0.800 | 1 | 0 |
| 9409 | 9 | 3 | 3 | 0.333 | 6 | 0 |
| 9410 | 9 | 5 | 5 | 0.556 | 4 | 0 |

Interpretation boundary: incomplete ring runs are excluded from completed-pair
aggregates rather than truncated or imputed. Topology-sensitive conclusions
must distinguish parser-local candidate signals from stateful, path,
link-discovery, concurrency, and multi-device behaviors.
