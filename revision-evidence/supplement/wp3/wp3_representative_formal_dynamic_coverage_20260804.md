# WP3 Representative Formal-Run Dynamic Coverage

This evidence comes from an instrumented full/no-Decoder pair using the
same formal seed 9435. Both arms use 50 initial strategies and 52 total
strategies, leaving two post-initial evolutionary slots. It is representative
dynamic execution evidence, not coverage of the 30-seed campaign and not unit
test coverage.

| Arm | Python process | Statements | Covered | Statement % | Branches | Covered branches | Duration (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| full | generator | 2556 | 1865 | 72.97 | 981 | 611 | 1694.904 |
| full | harness | 2242 | 1578 | 70.38 | 731 | 416 | 1694.904 |
| no_decoder | generator | 2556 | 1384 | 54.15 | 981 | 416 | 1590.346 |
| no_decoder | harness | 2242 | 1577 | 70.34 | 731 | 414 | 1590.346 |

## Per-Decoder-Module Coverage

| Arm | Module | Statements | Covered | Statement % | Branches | Covered | Branch % |
|---|---|---:|---:|---:|---:|---:|---:|
| full | `decoder_runtime.py` | 24 | 11 | 45.83 | 4 | 1 | 25.00 |
| full | `floodlight_parser.py` | 130 | 119 | 91.54 | 40 | 35 | 87.50 |
| full | `onos_parser.py` | 129 | 118 | 91.47 | 40 | 35 | 87.50 |
| full | `odl_parser.py` | 131 | 123 | 93.89 | 40 | 36 | 90.00 |
| full | `ryu_parser.py` | 149 | 115 | 77.18 | 38 | 31 | 81.58 |
| no_decoder | `decoder_runtime.py` | 24 | 5 | 20.83 | 4 | 0 | 0.00 |
| no_decoder | `floodlight_parser.py` | 130 | 22 | 16.92 | 40 | 0 | 0.00 |
| no_decoder | `onos_parser.py` | 129 | 22 | 17.05 | 40 | 0 | 0.00 |
| no_decoder | `odl_parser.py` | 131 | 22 | 16.79 | 40 | 0 | 0.00 |
| no_decoder | `ryu_parser.py` | 149 | 26 | 17.45 | 38 | 0 | 0.00 |

## Interpretation Boundary

- This is one same-seed reduced-budget representative pair, not the 30-seed WP3 campaign.
- Coverage records Python generator and harness processes only; Java controller and kernel/OVS code are outside the denominator.
- Generator and harness denominators are intentionally separate and must not be averaged as if they were one module.
- Instrumentation overhead means these runs must not replace uninstrumented timing results.
- Full and no-Decoder coverage percentages are descriptive for this pair; they are not inferential effect estimates.
- Process denominators are reported separately, so generator and harness percentages are not averaged.
