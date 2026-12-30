# Release review — 12 November 2026

Baseline: `18f76e56ecfffc8a18055bf7d8e4b4d73e563f09`.
The review did not change the revision that the machine cores use.

## Findings and corrections

Production RTL is unchanged. Added 1647 reset/remap/stable-payload checks and corrected resolved build-directory guards. The remap negative now identifies the earlier same-edge contract failure introduced by expanded coverage.

## Validation

34021373 properties, 4209664 byte cases, complete 2097152-byte storage sweep, delays 0/7/47; both compiled negatives detected.

[Exact results and hashes](../evidence/review-20261112/summary.json).
Failed baselines and full logs remain in the review build archive. Expected
negative failures are distinct from tool failures; no hardware expectation is
replaced with a DUT-generated answer.

## Fidelity and optimization boundaries

Lo-tech r02 functional register ABI; deterministic reset and abstract backing RAM are declared FPGA policies, not ISA electrical or PCB fidelity.

The generic memory FSM serves other hosts and is already pruned when PC1512 uses only page registers. Do not delete useful interfaces for a misleading saving.

No new full-core fit, board timing, commercial BIOS/DOS boot or physical test
is claimed. Changed RTL needs host regression and fit/timing before adoption.
Unchanged logic does not imply every silicon behavior is known. No module is
removed merely to achieve an area target.

## Source-package preparation

README and current interface material are reviewed in English. New tests,
source lists where needed and limitations accompany the code. Historical
intake/provenance records are retained; additive maintenance records bind
changes to baseline/current hashes. Package checks verify file integrity,
local Markdown links, replacement characters and unexpected binary payloads.
Licenses and required reference records are intentional source-package
contents, not temporary waste.

The review did not include a release, an update of the machine cores that use
the component, or any operation on a board (SD copy, JTAG, ARM or flash).
Primary recommendation: **validate further**.
