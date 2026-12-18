# WP3 Python Unit Branch Coverage Summary

Timestamp: 2026-07-17T21:22:03Z

This evidence covers the instrumentable Python DiffController harness,
generator, REST adapter, OpenFlow proxy, and Decoder adapter code exercised by
the existing unit test suite. It does not cover the Java controller
implementations, Dockerized controller runtime code, or the prebuilt Decoder
JARs; those denominators are incompatible and must not be combined with the
Python coverage denominator.

## Command

```bash
PYTHONPATH=$PWD/DiffController:$PWD/DiffController/networkcontrol:$PWD \
COVERAGE_FILE=revision/runs/wp3-python-coverage-unit-r1/.coverage \
revision/.venv/bin/python -m coverage run --branch --source=DiffController \
  -m pytest DiffController/tests -q \
  --junitxml=revision/runs/wp3-python-coverage-unit-r1/junit.xml

PYTHONPATH=$PWD/DiffController:$PWD/DiffController/networkcontrol:$PWD \
COVERAGE_FILE=revision/runs/wp3-python-coverage-unit-r1/.coverage \
revision/.venv/bin/python -m coverage json --omit='DiffController/tests/*' \
  -o revision/statistics/wp3_python_unit_branch_coverage_omit_tests.json

PYTHONPATH=$PWD/DiffController:$PWD/DiffController/networkcontrol:$PWD \
COVERAGE_FILE=revision/runs/wp3-python-coverage-unit-r1/.coverage \
revision/.venv/bin/python -m coverage report --omit='DiffController/tests/*' \
  --format=markdown \
  > revision/statistics/wp3_python_unit_branch_coverage_omit_tests.md
```

The first collection attempt exposed a test-environment issue: one
`asyncio.Queue()` unit test relied on an implicit event loop. The test was
updated to create and close an event loop locally before the final coverage run.
No runtime experiment code was changed for this coverage artifact.

## Result

- Test result: 105 passed.
- Coverage tool: coverage.py 7.6.1 with branch coverage enabled.
- Production-code report, omitting `DiffController/tests/*`:
  - 10,874 / 44,582 statements covered.
  - 546 / 12,483 branches covered.
  - 200 partial branches.
  - Combined statement/branch coverage reported by coverage.py: 20%.

Selected production modules:

| Module | Coverage | Lines covered / statements | Branches covered / branches |
|---|---:|---:|---:|
| `DiffController/DecoderGuider/decoder_runtime.py` | 71% | 18 / 24 | 2 / 4 |
| `DiffController/DecoderGuider/floodlight_parser.py` | 43% | 57 / 130 | 16 / 40 |
| `DiffController/DecoderGuider/onos_parser.py` | 43% | 57 / 129 | 16 / 40 |
| `DiffController/DecoderGuider/odl_parser.py` | 43% | 57 / 131 | 16 / 40 |
| `DiffController/DecoderGuider/ryu_parser.py` | 41% | 61 / 149 | 16 / 38 |
| `DiffController/generation/OFProxyHandler.py` | 40% | 122 / 302 | 24 / 66 |
| `DiffController/DiffController.py` | 46% | 309 / 641 | 72 / 179 |
| `DiffController/OpenFlowProxy/proxy.py` | 32% | 255 / 695 | 42 / 232 |

## Evidence paths

- Raw coverage database:
  `revision/runs/wp3-python-coverage-unit-r1/.coverage`
- JUnit test report:
  `revision/runs/wp3-python-coverage-unit-r1/junit.xml`
- HTML report:
  `revision/runs/wp3-python-coverage-unit-r1/htmlcov/index.html`
- Full report including tests:
  `revision/statistics/wp3_python_unit_branch_coverage.json`
- Production-code report omitting tests:
  `revision/statistics/wp3_python_unit_branch_coverage_omit_tests.json`
- Production-code Markdown table:
  `revision/statistics/wp3_python_unit_branch_coverage_omit_tests.md`

## Interpretation boundary

This artifact is code/branch coverage for the Python-side harness and adapters,
not path coverage and not controller implementation coverage. WP3 still needs
the remaining formal paired seeds, final paired statistics, and a paper-facing
statement that reports Python coverage separately from state-space/path-proxy
metrics and from non-instrumented controller or Decoder JAR components.
