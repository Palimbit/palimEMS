# Optional LTEMM and RAMdrive test

The component neither distributes nor downloads LTEMM, DOS or RAMDRIVE. Its
standalone test does not need them. Historical compatibility was measured in
the simulated PC1512 guest, not by running a DOS driver on the host computer.
With legally supplied, verified working copies, the recorded configuration was:

```dos
DEVICE=LTEMM.EXE /p:D000 /i:260
DEVICE=RAMDRIVE.SYS 256 /A
FILES=20
```

Place those entries in CONFIG.SYS. LTEMM is loaded as a DEVICE driver, not a
command at the DOS prompt. Enable 2 MiB EMS with frame D0000h and I/O260h, and
reboot MS-DOS3.20. The historical result was 128 total pages, 112 free after
allocating the 256 KiB RAMdrive.

The authored source `sim/ems_dos_check.asm` can be assembled using NASM:

```sh
nasm -f bin sim/ems_dos_check.asm -o build/EMSCHK.COM
```

Create the output directory first. No binary is bundled. The guest checks EMS
allocation, mapping, saved contexts and release, then creates/reopens/compares
196608 bytes and EOF in `C:\EMSTEST.BIN`. Its profile is deliberately specific:
MS-DOS3.20, 128 EMS pages and an already installed 256 KiB RAMdrive.

**Run this guest only on a disposable setup where C: is that RAMdrive. Disable
HDs and other devices that could occupy C:.** It writes a file and must not be
used against an existing data disk. Expected text: `EMS AND RAMDRIVE PASS`.
A complete BIOS/FDC/DMA/SDRAM run needs the consumer and its private inputs;
those are not standalone dependencies shipped in this repository.
