# palimEMS

A 2 MB expanded memory (EMS) card for FPGA recreations of PC/XT-class
computers, written in SystemVerilog.

**License: [GPL-3.0-or-later](LICENSE).** It is free software, and any core
that includes it has to be distributed with its source under the same terms.

The card follows the register interface of the Lo-tech 2MB EMS Board, so the
existing LTEMM driver for that board works with it. This project is not
affiliated with or endorsed by Lo-tech, and it contains none of their board
designs or software.

It was first written for an Amstrad PC1512 core and later pulled out into its
own project. Nothing in it depends on that machine.

## Version

0.1.0

The tag `v0.1.0` of this repository marks the commit of this version. Its RTL is
the one of commit `2084427` of `palimEMS-dev`, the development repository.

## Status

This is a first, experimental release. The module passes its own simulation
tests, and an earlier revision ran the real LTEMM driver under MS-DOS inside
a simulation of the PC1512 core. It has not been tested on a physical ISA bus,
and it has only been built with Quartus for Cyclone IV.

In a Cyclone IV E it takes about 100 logic elements and 75 registers, not
counting the 2 MB of memory, which your core provides.

## How it was made

This component was made with generative AI through agentic development: AI coding
agents did the work under the author's direction.

The tests in this repository are the evidence that it works.

## Experimental, no warranty

Treat this as an experimental project for retrocomputing and learning. It is
not ready for production use and is not meant for commercial, industrial or
safety-related designs.

As the GPL says, it comes with no warranty of any kind. If you use it, you do
so at your own risk, and the author accepts no responsibility for the results.

## What it does

EMS gives DOS programs more memory than the 640 KB the machine can address
directly. The card exposes a 64 KB window in upper memory, split into four
16 KB slots, and each slot can be pointed at any of 128 pages of extra memory.

The module holds the four page registers and translates accesses to the window
into accesses to a 2 MB block of memory. It does not contain that memory: your
core supplies it, for example from SDRAM.

## Using it in a core

There is one module, `palim_ems`, in `rtl/palim_ems.sv`. It uses a single
clock and a synchronous reset.

| Setting | Values |
| --- | --- |
| `frame_select` | Window at 0 = C0000h, 1 = D0000h, 2 = E0000h; 3 disables it |
| `io_select` | Registers at 0 = 260h, 1 = 264h, 2 = 268h, 3 = 26Ch |
| Page registers | One byte each; pages 0 to 127 exist, 128 to 255 read as empty |
| Memory side | 21-bit byte address into the 2 MB block your core provides |

A few things to know before wiring it up:

- Like the real card, it decodes only address lines A9 to A2 for I/O.
- The page registers cannot be read back.
- It handles one byte at a time. Splitting 16-bit accesses and sharing the
  bus between the CPU and DMA are the job of your core.
- After reset every slot is unmapped; the driver has to program the pages.

[docs/interface.md](docs/interface.md) describes every signal and the
handshakes in detail. A core can also use only the page registers and do the
address translation itself, which is what the PC1512 and PC2086 cores do.

## Testing

You need Python 3.10 or later, Verilator, a C++20 compiler and GNU make. The
scripts do not download anything and never touch hardware. Development is
done on Windows with MSYS2 UCRT64; other platforms should work but are not
tested.

```sh
python tools/run_ems_card.py --output build/unit
python tools/run_ems_card.py --output build/negative-alias --negative alias-page
python tools/run_ems_card.py --output build/negative-map --negative live-map
```

The first command runs the tests. The other two break the design on purpose
and check that the tests notice. Each `--output` directory has to be new and
inside `build/`. If the tools are not on your PATH, use `--verilator`,
`--verilator-root`, `--make` and `--toolchain-bin`.

The tests write and read all 2,097,152 bytes through every slot, and cover
empty pages, I/O address aliases, slow memory, and reset in the middle of an
access.

## What is and is not covered

- This models how the card behaves for software. It is not an electrical
  model of the ISA bus or of the original board.
- It is not an EMS driver. You still need one, such as LTEMM, which is not
  included here.
- The DOS run with LTEMM was a simulation of the PC1512 core with an earlier
  revision. It shows the card works there, not that every program or machine
  will.
- Everything above is simulation. Fitting, timing and testing on a board are
  the job of the core that uses the card.

[docs/validation.md](docs/validation.md) goes through the evidence,
[docs/dos-test.md](docs/dos-test.md) describes the optional DOS check, and
[docs/release-review.md](docs/release-review.md) lists the findings of an
earlier review.

## License

Copyright (c) 2026 rtzor (Palimbit).

palimEMS is released under the
[GNU General Public License, version 3 or later](LICENSE)
(GPL-3.0-or-later). That is the only license it is offered under.

In practice: if you distribute an FPGA core that includes this card, the core
has to be distributed with its source under compatible terms.

One optional measurement tool carries a
[GPL-2.0-or-later](LICENSES/GPL-2.0-or-later.txt) header and is used here
under the "or later" option. [NOTICE.md](NOTICE.md) has the references.

The repository contains no Lo-tech board design, no LTEMM, and no DOS, BIOS,
fonts or disk images.

## Project history and records

Until 19 November 2026 the module was called `pc1512_ems_lotech`, after the
first machine it was written for. It was renamed before the first release and
there is no compatibility alias.

The project keeps a hash trail of where every file came from, in
`verification/`. Records and evidence written before the rename
still use the old names; that is intentional. These commands check the trail:

```sh
python tools/check_package.py
python tools/check_release.py
python tools/rename_record.py
```

The trail continues through later maintenance records in `verification/`,
such as `verification/cleanup-20261217.json`. These commands verify file
inventories and hashes. They say nothing about whether the card works.

Development happens in a private repository, `palimEMS-dev`. The repository
`palimEMS` receives the versions that are released.
