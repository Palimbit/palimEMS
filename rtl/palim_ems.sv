// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026 rtzor (Palimbit). See LICENSE.
//
// 2 MB expanded memory card with the register interface of the Lo-tech
// 2MB EMS Board r02. Four write-only page registers map the four 16 KB slots
// of a 64 KB window in upper memory onto 128 pages of backing memory that the
// host provides. Functional model only: no ISA electrical timing, and the
// page latches have a defined reset value. The host arbitrates CPU and DMA
// before the guest memory port. See docs/interface.md.
module palim_ems(
    input wire clk,reset,enabled,
    input wire [1:0] frame_select,io_select, // C/D/E/invalid;260/264/268/26C
    input wire io_valid,output wire io_ready,input wire io_write,
    input wire [15:0] io_address,input wire [7:0] io_wdata,
    output wire io_hit,output reg io_rsp_valid,input wire io_rsp_ready,
    output wire [7:0] io_rdata,
    input wire mem_valid,output wire mem_ready,input wire mem_write,
    input wire [19:0] mem_address,input wire [7:0] mem_wdata,
    output wire mem_rsp_valid,input wire mem_rsp_ready,output reg [7:0] mem_rdata,
    output wire ram_valid,input wire ram_ready,output reg ram_write,
    output reg [20:0] ram_address,output reg [7:0] ram_wdata,
    input wire ram_rsp_valid,output wire ram_rsp_ready,input wire [7:0] ram_rdata,
    output wire [31:0] page_probe
);
    reg [7:0] pages[0:3];
    reg [1:0] state;
    localparam [1:0] IDLE=0,REQUEST=1,WAIT_REPLY=2,DONE=3;
    wire frame_hit=enabled && frame_select!=3 &&
        mem_address[19:16]==(4'hc+{2'b0,frame_select});
    wire [7:0] selected_page=pages[mem_address[15:14]];
    // ISA card decodes A9..A2, not the upper six I/O address bits.
    assign io_hit=enabled && io_address[9:4]==6'h26 && io_address[3:2]==io_select;
    /* verilator lint_off UNUSEDSIGNAL */
    wire unused_address=&{1'b0,io_address[15:10]};
    /* verilator lint_on UNUSEDSIGNAL */
    assign io_ready=!reset && (!io_rsp_valid || io_rsp_ready);
    assign io_rdata=8'hff; // page latches have no readback on the card
    assign page_probe={pages[3],pages[2],pages[1],pages[0]};
    assign mem_ready=state==IDLE && !reset;
    assign mem_rsp_valid=state==DONE && !reset;
    assign ram_valid=state==REQUEST && !reset;
    assign ram_rsp_ready=state==WAIT_REPLY && !reset;
    integer i;
    always @(posedge clk)begin
        if(reset)begin
            state<=IDLE;io_rsp_valid<=0;mem_rdata<=8'hff;
            ram_address<=0;ram_wdata<=0;ram_write<=0;
            // All slots start unmapped. The card's HCT573 latches have no
            // specified power-up value; this reset value is a design choice.
            for(i=0;i<4;i=i+1)pages[i]<=8'hff;
        end else begin
            if(io_rsp_valid && io_rsp_ready)io_rsp_valid<=0;
            if(io_valid && io_ready)begin
                io_rsp_valid<=1;
                if(io_hit && io_write)pages[io_address[1:0]]<=io_wdata;
            end
            case(state)
                IDLE:if(mem_valid && mem_ready)begin
                    // The mapping is captured at acceptance: later register
                    // writes or disable cannot redirect an outstanding transfer.
                    ram_address<={selected_page[6:0],mem_address[13:0]};
                    ram_write<=mem_write;ram_wdata<=mem_wdata;
                    mem_rdata<=8'hff;
                    if(frame_hit && !selected_page[7])state<=REQUEST;
                    else state<=DONE; // pages 128-255 are absent, no wraparound
                end
                REQUEST:if(ram_ready)state<=WAIT_REPLY;
                WAIT_REPLY:if(ram_rsp_valid)begin mem_rdata<=ram_write?8'hff:ram_rdata;state<=DONE;end
                DONE:if(mem_rsp_ready)state<=IDLE;
            endcase
        end
    end
endmodule
