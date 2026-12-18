# WP3 Paired Formal Analysis

Pairs analyzed: 30

This is the frozen initial 30-pair formal WP3 analysis.

| Metric | Mean full | Mean no-Decoder | Mean delta | 95% bootstrap CI | Wilcoxon p | Holm p | Rank-biserial |
|---|---:|---:|---:|---:|---:|---:|---:|
| differential_cases | 11.266666666666667 | 10.0 | 1.2666666666666666 | 0.36666666666666664 to 2.1666666666666665 | 0.01597297191619873 | 0.09583783149719238 | 0.5476923076923077 |
| execution_success_cases | 1.9 | 1.9333333333333333 | -0.03333333333333333 | -0.23333333333333334 to 0.16666666666666666 | 0.8310546875 | 1.0 | -0.09090909090909091 |
| unique_strategies | 60.0 | 59.733333333333334 | 0.26666666666666666 | 0.0 to 0.7666666666666667 | 0.5 | 1.0 | 1.0 |
| unique_message_types | 26.0 | 26.0 | 0.0 | 0.0 to 0.0 | None | None | None |
| unique_action_sequences | 4.733333333333333 | 4.6 | 0.13333333333333333 | 0.03333333333333333 to 0.26666666666666666 | 0.125 | 0.5 | 1.0 |
| unique_actions | 3.533333333333333 | 3.533333333333333 | 0.0 | 0.0 to 0.0 | None | None | None |
| unique_state_delta_signatures | 12.633333333333333 | 11.033333333333333 | 1.6 | 0.8333333333333334 to 2.3674999999999877 | 0.00037276744842529297 | 0.0026093721389770508 | 0.78 |
| state_delta_cases | 13.833333333333334 | 12.633333333333333 | 1.2 | 0.36666666666666664 to 2.1 | 0.018977344036102295 | 0.09583783149719238 | 0.5213675213675214 |
| time_to_first_differential_seconds | 129.6 | 125.43333333333334 | 4.166666666666667 | -36.001666666666665 to 46.767499999999984 | 0.9405548572540283 | 1.0 | 0.025362318840579712 |
| duration_seconds | 1642.040007770332 | 1567.749015266002 | 74.29099250433016 | 67.40311099478238 to 81.8015850970563 | 1.862645149230957e-09 | 1.4901161193847656e-08 | 1.0 |

## Time-to-first RMST

- Tau: 457.0 seconds
- Full RMST: 129.60000000000002 seconds
- No-Decoder RMST: 125.43333333333334 seconds
- Event counts: full 30, no-Decoder 30

## Interpretation boundary

Formal WP3 statistics compare differential-signal counts and state-space metrics only; they do not classify findings as vulnerabilities.
