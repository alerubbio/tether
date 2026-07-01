"""Tether core — stdlib-only context-infrastructure primitives.

Modules:
    locations     resolve state-home paths
    memory        load/parse/grep/rank memory files
    memory_graph  related-link graph, broken + one-way link detection
    memory_index  MEMORY.md and MEMORY-INDEX.json generation/validation
    memory_trim   staleness candidates
    pickups       in-flight project state lifecycle
    ledger        append-only session event log
    skills        skill registry, structure audit, scrub scan
"""

__version__ = "0.1.0"
