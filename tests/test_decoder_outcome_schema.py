import sys
import unittest
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
DECODER_DIR = PROJECT_DIR / "DecoderGuider"
GENERATION_DIR = PROJECT_DIR / "generation"
sys.path.insert(0, str(PROJECT_DIR))
sys.path.insert(0, str(DECODER_DIR))
sys.path.insert(0, str(GENERATION_DIR))

from generation.evolve import (  # noqa: E402
    DECODER_EXCEPTION_FAMILIES,
    _decoder_vector_predicate,
    _normalize_decoder_outcome,
)


class DecoderOutcomeSchemaTests(unittest.TestCase):
    def test_adapter_specific_details_map_to_finite_families(self):
        cases = {
            "java.lang.IllegalArgumentException": "invalid_value",
            "BufferUnderflowException": "truncated_or_underflow",
            "ProtocolError while parsing": "protocol_parse_error",
            "ClassNotFoundException": "adapter_dependency_error",
            "operation timeout": "timeout",
            "NoneType": "unspecified_decode_failure",
        }
        for detail, expected in cases.items():
            with self.subTest(detail=detail):
                outcome = _normalize_decoder_outcome("controller", ("fail", detail))
                self.assertEqual(outcome["normalized_exception_family"], expected)
                self.assertIn(outcome["normalized_exception_family"], DECODER_EXCEPTION_FAMILIES)
                self.assertEqual(outcome["adapter_exception_detail"], detail)

    def test_success_uses_none_family(self):
        outcome = _normalize_decoder_outcome("ryu", ("succeed", ""))
        self.assertEqual(outcome["normalized_exception_family"], "none")
        self.assertEqual(outcome["adapter_exception_detail"], "")

    def test_predicate_uses_status_not_exception_family(self):
        vector = {
            name: _normalize_decoder_outcome(name, result)
            for name, result in {
                "ryu": ("succeed", ""),
                "floodlight": ("succeed", ""),
                "onos": ("fail", "java.lang.IllegalArgumentException"),
                "opendaylight": ("fail", "BufferUnderflowException"),
            }.items()
        }
        self.assertEqual(_decoder_vector_predicate(vector), "mixed")


if __name__ == "__main__":
    unittest.main()
