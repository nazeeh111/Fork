# Minimal lab and agent adapters

[The agent client](agent.py) runs a child process with JSON lines, pins its returned receipt, inspects one proposal, and can recheck the next receipt without trusting the process. A power-limit example uses a worst-case reserve for an omitted series port. Run from the source tree with `python -m integrations.agent examples/rail --out work/client --reserve-mohm 1`.

[The thermal compiler](thermal.py) has no dependency on Fork. It returns ordinary JSON data. The consumer uses the same independent checker as the circuit workflow. It includes an idealized noiseless example for an exact cost calculation, separate from the finite-precision case.

[The trial scorer](trial.py) binds a baseline to a proposed measurement and revised forecast. It refuses target leakage in the observed pilot or chosen test, wrong conditions, stale digests and unapproved physical responses. The operator must independently validate authorization and timing. The only shipped trials use synthetic circuits or licensed archive readings.

See [the interface guide](../docs/engineering.md), [the local acquisition protocol](../docs/protocol.md) and [record formats](../docs/evidence.md). A lab may implement another custodian by returning a valid observation. Do not put laboratory credentials or command strings in a design or receipt.
