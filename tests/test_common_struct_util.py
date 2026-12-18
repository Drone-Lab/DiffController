import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
PYLOXI_DIR = PROJECT_DIR / "pyloxi3"
sys.path.insert(0, str(PROJECT_DIR))
sys.path.insert(0, str(PYLOXI_DIR))

from loxi import of13 as ofp  # noqa: E402
from OpenFlowProxy.common_struct_util import (  # noqa: E402
    entries_struct_add_process,
    entries_struct_process,
)


def test_port_desc_hw_addr_mod_converts_generated_list_text_before_pack():
    message = ofp.message.port_desc_stats_reply(
        xid=1,
        flags=0,
        entries=[ofp.common.port_desc(hw_addr=[0, 0, 0, 0, 0, 0])],
    )

    result = entries_struct_process(
        message,
        "entries.port_desc.hw_addr",
        "[145, 3, 203, 151, 220, 215]",
    )

    assert result.entries[0].hw_addr == [145, 3, 203, 151, 220, 215]
    assert isinstance(result.pack(), bytes)


def test_flow_stats_add_converts_generated_match_list_to_loxi_match():
    message = ofp.message.flow_stats_reply(xid=1, flags=0, entries=[])
    value = {
        "table_id": 0,
        "duration_sec": 0,
        "duration_nsec": 0,
        "priority": "0x15f9",
        "idle_timeout": "0x6e6d",
        "hard_timeout": "0xfbe",
        "flags": "0xccba",
        "cookie": "0x40acc27e",
        "packet_count": "0xe9836a77f73a29b",
        "byte_count": "0xdb6d7c8e3a6cc9d6",
        "match": [
            {"in_port": "0x1b04c825"},
            {"in_phy_port": "0x2c5295a0"},
            {"ip_proto": "0x3c"},
            {"eth_src": [142, 140, 73, 151, 166, 54]},
            {"eth_type": "0x737"},
        ],
        "instructions": [],
    }

    result = entries_struct_add_process(
        message,
        value,
        "entries.flow_stats_entry",
    )

    entry = result.entries[0]
    assert isinstance(entry.match, ofp.common.match)
    assert [field.__class__.__name__ for field in entry.match.oxm_list] == [
        "in_port",
        "in_phy_port",
        "ip_proto",
        "eth_src",
        "eth_type",
    ]
    assert isinstance(result.pack(), bytes)
