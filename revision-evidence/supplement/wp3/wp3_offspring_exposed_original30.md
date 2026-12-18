# WP3 Offspring-Exposed Original-Seed Analysis

Cases 1--50 are shared pre-intervention initialization and are excluded from
Decoder-effect estimation here. This analysis uses cases 51--60 and only the
prespecified original seeds 9401--9430.

- Complete original pairs: 25/30.
- Full arms with all ten offspring outcomes missing: 9416, 9423, 9424, 9427, 9428.
- No later replacement seeds or outcome imputation are used.

| Metric | All-30 mean-delta bounds | 95% bootstrap identification band | Complete-25 delta [95% CI] | Wilcoxon p | Holm p |
|---|---:|---:|---:|---:|---:|
| differential_cases | [0.667, 2.333] | [0.200, 3.733] | 0.800 [0.240, 1.480] | 0.03125 | 0.09375 |
| execution_success_cases | [0.033, 1.700] | [0.000, 3.067] | 0.040 [0.000, 0.120] | 1.0 | 1.0 |
| state_delta_cases | [0.733, 2.400] | [0.200, 3.833] | 0.880 [0.240, 1.640] | 0.03125 | 0.09375 |

The all-original-seed analysis partially identifies candidate-signal effects without replacing or imputing the five full arms that stopped at case 50. The 25-pair analysis is conditional on completing all ten offspring cases and is sensitivity evidence, not an intention-to-treat estimate. Confirmed-vulnerability yield is not part of this analysis.
