# WP3 Decoder Guider Definition

## Purpose

The Decoder Guider is an offline pre-execution filter for generated strategies. It mutates the fixed OpenFlow packet sequence `DiffController/DecoderGuider/of13_sequence.pcap`, parses the resulting message sequence with the four controller decoder libraries, and uses only the four-controller parse-status vector to prioritize generated children.

Decoder evidence is not, by itself, a controller-state finding. It is an intermediate signal used to guide which generated strategies enter the execution queue and population.

## Adapter Inputs

Each adapter receives:

- the fixed OpenFlow 1.3 packet sequence PCAP;
- one generated strategy string;
- the adapter-specific decoder implementation:
  - Ryu: Python OpenFlow parser;
  - Floodlight: Java OpenFlowJ through JPype;
  - ONOS: Java OpenFlowJ through JPype;
  - OpenDaylight: Java OpenFlowJava through JPype.

Before offline parsing, `DELAY` actions are removed from the strategy because offline parsing is structural and does not model time.

## Normalized Outcome Schema

Starting with Decoder-vector schema version 2, each controller outcome is normalized as:

| Field | Meaning |
|---|---|
| `controller` | One of `ryu`, `floodlight`, `onos`, or `opendaylight`. |
| `parse_status` | `success`, `fail`, or an adapter-provided unknown status. Legacy `succeed` maps to `success`; legacy `fail` maps to `fail`. |
| `normalized_exception_family` | One finite diagnostic family: `none`, `truncated_or_underflow`, `invalid_value`, `unsupported_message`, `protocol_parse_error`, `adapter_dependency_error`, `timeout`, `unspecified_decode_failure`, or `unknown_adapter_status`. |
| `adapter_exception_detail` | Raw adapter-specific detail retained for audit; never used by the selection predicate. |
| `failing_message_index` | Zero-based index in the processed message sequence where the first decoder failure occurred. `null` for success. |
| `failing_message_type` | Wire-level OpenFlow message type for the failing processed message when available. |
| `decoded_message_type` | `|`-separated adapter decoded message class names for successfully decoded messages before completion or failure. |
| `legacy_result` | Raw adapter tuple preserved for audit compatibility. |

The full Decoder-vector record also stores:

- `strategy` and `father_strategy`;
- `parse_status_vector`;
- `discrepancy_predicate`;
- selection diagnostics: `selection_saved_reason`, `selection_mutate_weight`, `selection_no_good_count`, and `selection_handicap`.

## Adapter Mapping

| Adapter | Raw status source | Exception family | Failing index/type | Decoded type |
|---|---|---|---|---|
| Ryu | Python parser tuple status | Raw Python detail mapped to the finite family list above | The current processed-message loop index and OpenFlow wire type | Ryu parser class names such as `OFPHello` and `OFPPacketIn` |
| Floodlight | Java OpenFlowJ call through JPype | Raw JPype/Java detail mapped to the finite family list above | The current Java message loop index and OpenFlow wire type | Java OpenFlowJ class names such as `OFHelloVer13` |
| ONOS | Java OpenFlowJ call through JPype | Raw JPype/Java detail mapped to the finite family list above | The current Java message loop index and OpenFlow wire type | Java OpenFlowJ class names such as `OFHelloVer13` |
| OpenDaylight | Java OpenFlowJava call through JPype | Raw JPype/Java detail mapped to the finite family list above | The current Java message loop index and OpenFlow wire type | OpenDaylight class names with `Impl` removed, such as `PacketInMessage` |

## Discrepancy Predicate

For each generated child, define:

`V = (status_ryu, status_floodlight, status_onos, status_opendaylight)`

where each component is the normalized `parse_status`.

The predicate is:

- `all_success`: all four components are `success`;
- `all_fail`: no component is `success`;
- `mixed`: at least one component is `success` and at least one component is not `success`.

Exception families are diagnostic only. They are logged to explain adapter failures, but strategy selection does not branch on exception family. Selection uses only the raw adapter status at tuple index 0, which maps directly to the normalized parse status.

## Selection Rule

Current selection behavior in `DiffController/generation/evolve.py`:

```text
for each generated child not seen before:
    run Ryu, Floodlight, ONOS, and OpenDaylight decoders
    normalize and append the Decoder-vector record

    if V is all_success:
        child.mutate_weight = 0
        father.no_good_count += 1
        do not enqueue the child from this selection step

    else if V is mixed:
        child.mutate_weight += 2
        child.saved_reason = "++"
        reduce father's no_good_count by up to 2
        enqueue the child and keep it in the population

    else if V is all_fail:
        write diagnostic interesting_strategy evidence
        decrement child.mutate_weight by 1 if possible
        child.saved_reason = "+"
        enqueue the child and keep it in the population
```

The no-Decoder control path skips adapter parsing and accepts every unseen generated child with `saved_reason = "++"`. This is why no-Decoder runs intentionally have zero Decoder-vector records.

## Reproducible Schema-v2 Smoke

Current evidence:

- All-success run: `revision/runs/smoke/decoder-schema-v2-all-success-20260804/`.
- Mixed run: `revision/runs/smoke/decoder-schema-v2-mixed-20260804/`.
- Both runs use `schema_version=2`, execute two repeats, retain normalized vectors,
  and checksum `summary.json` and `exit_code.txt`.
- The all-success run reports four successful adapters in both repeats.
- The mixed run reports Ryu `fail` with `unspecified_decode_failure` and the
  three Java adapters `success` in both repeats. The predicate is `mixed` in
  both repeats.
- Clean-environment replication:
  `revision/runs/clean-schema-v2-20260804/`. A new Python 3.8 venv was installed
  from the pinned constraints and requirements, `pip check` passed, and the
  independent all-success and mixed runs reproduced the same normalized-vector
  SHA-256 values as the first schema-v2 runs. The dependency freeze and a
  top-level checksum manifest are preserved with the run.

Earlier evidence retained for provenance:

- Run: `revision/runs/smoke/decoder-schema-v2-20260716T2025Z/`
- Command: `revision/.venv/bin/python revision/scripts/run_decoder_smoke.py --output-dir revision/runs/smoke/decoder-schema-v2-20260716T2025Z --repeats 1 --expected-result succeed`
- Integrity: `sha256sum -c checksums.sha256` passed.
- Follow-up legacy-tuple reproducibility run:
  `revision/runs/smoke/decoder-repro-20260719T084744Z/`.
  The command used the same fixed PCAP and adapter inputs with `--repeats 2`
  and `--expected-result succeed`; Ryu, Floodlight, ONOS, and OpenDaylight each
  returned `succeed` in both repeats. That earlier summary is schema version 1,
  so it does not by itself prove the schema-v2 intermediate-output contract.
  Input hashes and output checksums are
  summarized in
  `revision/findings/wp3_decoder_reproducibility_smoke_20260719.md`.

The smoke run decoded the fixed PCAP successfully on all four adapters and returned extended five-element tuples. Example Ryu result:

```json
[
  "succeed",
  "",
  null,
  "",
  "OFPHello|OFPSwitchFeatures|OFPBarrierReply|OFPDescStatsReply|OFPMeterFeaturesStatsReply|OFPGroupFeaturesStatsReply|OFPPortDescStatsReply|OFPTableStatsReply|OFPRoleReply|OFPGroupDescStatsReply|OFPGroupStatsReply|OFPMeterConfigStatsReply|OFPMeterStatsReply|OFPFlowStatsReply|OFPPortStatsReply|OFPQueueStatsReply|OFPGetConfigReply|OFPPortStatus|OFPEchoRequest|OFPEchoReply|OFPFlowRemoved|OFPPacketIn|OFPGetAsyncReply"
]
```

## Pilot Vector Example

The valid full-mode pilot `revision/runs/wp3-pilot-full-seed-9301-r2/` was collected before schema-v2 adapter expansion, so its records are schema version 1. It still validates the status-vector and paired-run pipeline. One mixed vector in that run had:

```json
{
  "parse_status_vector": {
    "ryu": "fail",
    "floodlight": "success",
    "onos": "success",
    "opendaylight": "success"
  },
  "discrepancy_predicate": "mixed",
  "selection_saved_reason": "++"
}
```

The full pilot recorded 449 Decoder-vector records: 210 `all_success`, 237 `mixed`, and 2 `all_fail`.

## Manuscript Implication

The revised paper should describe Decoder Guider as a parse-status-vector-based prioritizer, not as a direct vulnerability oracle. Exception categories should be described as diagnostic metadata unless a future code change makes them part of selection.
