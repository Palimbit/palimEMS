# EMS integration contract

## Clock, reset and configuration

`palim_ems` uses one clock and synchronous active-high reset. All request,
response and configuration inputs must be synchronous to that clock. There is
no backing storage, SDRAM controller or derived clock inside the component.

`enabled` qualifies the frame and I/O decode. `frame_select` 0/1/2 chooses
C0000h/D0000h/E0000h; 3 matches no memory. `io_select` 0/1/2/3 chooses four-byte
register groups at 260h/264h/268h/26Ch. Each 64 KiB frame has four 16 KiB slots,
selected by A15:A14. Registers hold eight bits; physical pages 0–127 are present,
and 128–255 behave as absent storage rather than wrapping around.

Backing byte address: `{pages[mem_address[15:14]][6:0], mem_address[13:0]}`.
`page_probe` exposes `{pages[3],pages[2],pages[1],pages[0]}` as an observer/host
adapter output, not as guest register readback. Guest I/O reads return FFh.
Decode compares A9:A2; A15:A10 are not decoded, so addresses alias as on the card. This is not electrical ISA
address/data timing qualification.

## I/O port

Request: `io_valid/io_ready`, `io_write`, `io_address[15:0]`, `io_wdata[7:0]`.
A rising edge with valid and ready accepts one request. `io_hit` tells the host
whether this component owns that address. The module acknowledges even unmatched
requests: its ready is not a universal machine READY or ownership signal.
A held valid level can be accepted again after a response, so the adapter must
track complete transactions and avoid duplicate device effects.

Response: `io_rsp_valid/io_rsp_ready`, `io_rdata[7:0]`. A response is held until
accepted. A page write takes effect at request acceptance, not when its response
is consumed. Simultaneous memory acceptance and page write use the **old** page
for that memory operation; the next memory acceptance uses the new page.

## Guest memory and backing storage

Guest request: `mem_valid/mem_ready`, `mem_write`, `mem_address[19:0]`,
`mem_wdata[7:0]`. One operation is outstanding until its response is consumed.
Address, write data and direction are captured on acceptance. Subsequent changes
to page registers, addresses or enable cannot redirect that accepted operation.
The host splits words and resolves crossings into another memory device.

Guest response: `mem_rsp_valid/mem_rsp_ready`, `mem_rdata[7:0]`. Data is held
under backpressure. Disabled/out-of-frame/absent-page reads return FFh and do not
access backing RAM. Such writes are discarded. Write acknowledgements also carry
FFh, without meaningful read data. The module has no `mem_hit` ownership output;
the host performs global decode before issuing a request.

Backing request: `ram_valid/ram_ready`, `ram_write`, `ram_address[20:0]`,
`ram_wdata[7:0]`. Address is a relative byte offset, not an absolute SDRAM address.
The request and payload remain stable until accepted. Backing response:
`ram_rsp_valid/ram_rsp_ready`, `ram_rdata[7:0]`. Every accepted request, including
a write, needs exactly one response. Hold an immediate response until ready;
REQUEST advances to WAIT_REPLY, so a transient response on the request-acceptance
edge alone is not consumed. No reordering or second outstanding request is allowed.

Reset cancels local state and initializes all pages to FFh; it does not erase
external storage or undo completed writes. The host must reset/drain its backing
service too, preventing a pre-reset response from answering a new request.
The deterministic FFh policy is not a claim about physical HCT573 power-up state.

## Host responsibilities

Reserve 2 MiB without collisions with conventional RAM, ROM, VRAM or DMA buffers.
Arbitrate CPU/DMA before the port, or capture translation per operation in separate
host adapters. Never let a page write change the address of an already accepted
request. Use one controller for shared SDRAM pins. Drain transactions and reset
the guest when changing the hardware configuration.

A host may use only the page registers and `page_probe` and translate CPU and
DMA addresses in its own adapters, tying the guest memory and backing ports
off; synthesis then removes the unused memory logic. The Amstrad PC1512 and
PC2086 cores use the card this way.
