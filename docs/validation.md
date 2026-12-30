# Validation scope

## Standalone regression (review of 12 November 2026)

The production RTL is unchanged. The expanded standalone regression checks
34,021,373 properties, compared with 34,019,726 in the historical baseline.
It retains the complete 2 MiB sweep, 4,209,664 byte cases, all pages/windows,
invalid mappings, intentional I/O aliases, word-boundary byte splits, response
backpressure and backend delays0/7/47.

Added cases cover reset before backing acceptance, while awaiting a response
and while holding a guest response, for reads and writes. Reset must suppress
stale responses and preserve only writes already committed to backing RAM.
Other new cases verify same-edge page programming uses the old map for the
accepted memory request, and captured payload remains stable under stalls.
The reset test resets the backing model too, as required by the public contract;
it does not claim recovery from an uncoordinated stale response.

Negative controls must compile and then fail the independent alias/remap
expectations. Tool failures do not count as detection. Results and exact hashes
are in the review evidence; no fresh DOS boot or full-machine fit is claimed.

## Historical evidence

`evidence/origin` preserves the initial 2026-10-27 stages. The separate
`evidence/extraction-20261028` repeats standalone tests and isolated Quartus fits.
Those stages remain historical records, not fresh qualification of this review.
An initial MSYS2 shell-path failure was fixed without changing RTL/expectations.
The initial DOS AUTOEXEC used @ECHO OFF, unsupported by that COMMAND.COM; the
reported guest completed after the warning. The later SDRAM-backed consumer
run removed that warning and detected128 pages/112 free, comparing196608bytes.

The later host integration exercised CPU/DMA, BIOS/FDC, shared SDRAM and its
command model. Its data shadow observed transfers; it did not provide DUT data
or READY. It used reset with an explicit warm-POST marker, not certification of
an uninterrupted cold POST. Historical full-core sizes are not current sizes
or the cost of the EMS mapper alone.

## Limits

No electrical ISA timing, undefined latch power-up state, physical-card delay,
other host's arbitration, DOS Plus compatibility or every LTEMM/machine pairing
is certified. The RTL offers the documented functional ABI; storage reservation,
menu and firmware loading belong to the parent. These checks do not change any
consumer, its VDU, SDRAM, ARM, flash or SD.
