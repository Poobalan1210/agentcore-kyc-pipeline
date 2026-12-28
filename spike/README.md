# Exploration scripts

Throwaway scripts from the early build, kept because [`docs/MEASUREMENTS.md`](../docs/MEASUREMENTS.md)
and [`docs/DECISIONS.md`](../docs/DECISIONS.md) rest on what they found. **Nothing here is part of
the app, is tested, or is needed to run or deploy it.**

- They were written against one AWS account. Its id is replaced by the placeholder `111122223333`,
  and the harness ids in them no longer mean anything, so set your own before running one.
- Many call live, billable services, and some write. Read a script before you run it, and
  above all `seed_synthetic_docs.py`, `live_run*.py`, `spike_harness.py`, `gate_g9.py`,
  `sfn_gate.py` and `negative_bypass.py`.
- Some describe an earlier design (the Router agent, `submit_*` tools) that has since changed.
- `*.txt` are captured outputs. `proj/` is a sample project made by the AgentCore CLI.

For checks that are maintained, use the `make` targets in the [project README](../README.md).
