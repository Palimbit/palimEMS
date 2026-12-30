// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026 rtzor (Palimbit). See LICENSE.
#include "Vpalim_ems.h"
#include "verilated.h"
#include <array>
#include <vector>
#include <iostream>
#include <stdexcept>
uint64_t checks=0;
void need(bool ok,const char*why){++checks;if(!ok)throw std::runtime_error(why);}
struct Lab {
 VerilatedContext c;Vpalim_ems d{&c};
 std::vector<unsigned char> ram=std::vector<unsigned char>(2*1024*1024);
 std::array<unsigned,4> map={255,255,255,255};
 bool pending=false,block_backend=false;unsigned wait=0,reply=0,requests=0,delay=0,cycles=0;
 void tick(){
  d.clk=0;d.ram_ready=!pending&&!block_backend&&(cycles%3!=1);d.ram_rsp_valid=pending&&wait==0;d.ram_rdata=reply;d.eval();
  bool a=d.ram_valid&&d.ram_ready,r=d.ram_rsp_valid&&d.ram_rsp_ready;
  unsigned addr=d.ram_address,data=d.ram_wdata;bool w=d.ram_write;
  d.clk=1;d.eval();c.timeInc(1);d.clk=0;d.eval();c.timeInc(1);cycles++;
  if(r)pending=false;if(pending&&wait)--wait;
  if(a){need(!pending&&addr<ram.size(),"bounded single backing request");pending=true;wait=delay;reply=ram[addr];if(w)ram[addr]=data;requests++;}
 }
 Lab(unsigned n):delay(n){d.enabled=1;d.frame_select=1;d.io_select=0;reset();}
 void reset(){d.reset=1;tick();d.reset=0;pending=false;map.fill(255);need(d.page_probe==0xffffffff,"deterministic unmapped reset");}
 void io(unsigned addr,unsigned data,bool write=true){
  d.io_valid=1;d.io_address=addr;d.io_wdata=data;d.io_write=write;d.io_rsp_ready=0;d.eval();need(d.io_ready,"I/O request ready");
  bool hit=d.enabled&&((addr&0x3fc)==(0x260+4*d.io_select));need(bool(d.io_hit)==hit,"I/O decode");
  tick();d.io_valid=0;if(write&&hit)map[addr&3]=data;
  for(unsigned i=0;i<delay+1;i++){need(d.io_rsp_valid&&d.io_rdata==255,"write-only I/O reply retained");tick();}
  d.io_rsp_ready=1;tick();d.io_rsp_ready=0;
 }
 unsigned byte(unsigned a,bool w=false,unsigned data=0,bool remap=false){
  unsigned slot=(a>>14)&3,p=map[slot];bool hit=d.enabled&&d.frame_select!=3&&(a>>16)==0xc+d.frame_select&&p<128;
  unsigned physical=p*16384+(a&16383),before=requests,expected=hit?(w?255:ram[physical]):255;
  block_backend=remap;
  d.mem_valid=1;d.mem_write=w;d.mem_address=a;d.mem_wdata=data;d.mem_rsp_ready=0;d.eval();need(d.mem_ready,"byte request ready");tick();d.mem_valid=0;
  if(remap){io(0x260+4*d.io_select+slot,(p+1)&127);d.enabled=0;block_backend=false;}
  unsigned n=0;while(!d.mem_rsp_valid&&n++<1000)tick();need(n<1000,"byte response watchdog");
  need(d.mem_rdata==expected,"physical page data");need(requests-before==unsigned(hit),"disabled or unmapped must not touch backing RAM");
  if(hit&&w)need(ram[physical]==data,"accepted mapping frozen");
  for(unsigned i=0;i<delay+2;i++){tick();need(d.mem_rsp_valid&&d.mem_rdata==expected&&!d.mem_ready,"memory response retained");}
  unsigned got=d.mem_rdata;d.mem_rsp_ready=1;tick();d.mem_rsp_ready=0;if(remap)d.enabled=1;return got;
 }
};
// Edge cases: reset at each transfer stage, same-edge remap, stalled request.
// Expectations come from the bus model, never from DUT state.
void edges(){
 for(unsigned stage=0;stage<3;stage++)for(bool write:{false,true}){
  Lab l(47);l.io(0x260,11);unsigned physical=11*16384+0x123;
  l.ram[physical]=0x52;l.block_backend=stage==0;
  l.d.mem_valid=1;l.d.mem_address=0xd0123;l.d.mem_write=write;l.d.mem_wdata=0xa6;l.d.mem_rsp_ready=0;l.tick();l.d.mem_valid=0;
  if(stage>=1){unsigned n=0;while(l.requests==0&&n++<1000)l.tick();need(n<1000,"backend acceptance watchdog");}
  if(stage==2){unsigned n=0;while(!l.d.mem_rsp_valid&&n++<1000)l.tick();need(n<1000,"reply acceptance watchdog");}
  unsigned before=l.requests;l.d.io_valid=0;l.d.mem_valid=0;l.reset();
  need(!l.d.mem_rsp_valid&&!l.d.ram_valid&&!l.d.io_rsp_valid,"reset clears both response paths");
  l.block_backend=false;l.d.mem_rsp_ready=1;
  for(unsigned n=0;n<100;n++){l.tick();need(!l.d.mem_rsp_valid&&!l.d.ram_valid,"no stale response after coordinated reset");}
  l.d.mem_rsp_ready=0;need(l.requests==before,"reset must not issue a deferred request");
  need(l.ram[physical]==((write&&stage>=1)?0xa6:0x52),"reset preserves already committed RAM, not unaccepted writes");
  l.io(0x260,11);need(l.byte(0xd0123)==l.ram[physical],"fresh transaction after reset");
 }
 {
  Lab l(7);l.io(0x260,7);l.ram[7*16384+5]=0x41;l.ram[9*16384+5]=0x72;
  l.d.io_valid=1;l.d.io_write=1;l.d.io_address=0x260;l.d.io_wdata=9;
  l.d.mem_valid=1;l.d.mem_write=0;l.d.mem_address=0xd0005;l.d.mem_rsp_ready=0;
  need(l.d.io_ready&&l.d.mem_ready,"simultaneous buses ready");l.tick();
  l.d.io_valid=0;l.d.mem_valid=0;l.map[0]=9;l.d.io_rsp_ready=1;l.tick();l.d.io_rsp_ready=0;
  unsigned n=0;while(!l.d.mem_rsp_valid&&n++<1000)l.tick();need(n<1000,"simultaneous response watchdog");
  need(l.d.mem_rdata==0x41,"same-edge memory acceptance uses prior page");
  l.d.mem_rsp_ready=1;l.tick();l.d.mem_rsp_ready=0;need(l.byte(0xd0005)==0x72,"next acceptance uses updated page");
 }
 {
  Lab l(0);l.io(0x260,13);l.block_backend=true;
  l.d.mem_valid=1;l.d.mem_address=0xd1234;l.d.mem_write=1;l.d.mem_wdata=0x6a;l.tick();l.d.mem_valid=0;
  for(unsigned n=0;n<40;n++){
   l.d.enabled=0;l.d.mem_address=0xe0000+n;l.d.mem_wdata=n;l.tick();
   need(l.d.ram_valid&&l.d.ram_address==13*16384+0x1234&&l.d.ram_write&&l.d.ram_wdata==0x6a,"backpressured request payload remains stable");
  }
  l.block_backend=false;unsigned n=0;while(!l.d.mem_rsp_valid&&n++<1000)l.tick();need(n<1000,"stable request completion watchdog");
  need(l.requests==1&&l.ram[13*16384+0x1234]==0x6a,"one effect from captured request");
 }
}
int main(){try{
 edges();
 unsigned bytes=0;
 for(unsigned delay:{0U,7U,47U}){
  Lab l(delay);
  l.byte(0xd0000);for(unsigned v=0;v<4;v++)l.io(0x260+v,0x80+v);
  l.byte(0xd0000);l.byte(0xdffff,true,0x33);
  // Every physical page, all four logical slots, byte and word-boundary offsets.
  for(unsigned p=0;p<128;p++)for(unsigned s=0;s<4;s++){
   l.io(0x260+s,p);
   for(unsigned o:{0U,1U,2U,16382U,16383U}){unsigned a=0xd0000+s*16384+o,v=(p*37+s*19+o)&255;l.byte(a,true,v);l.byte(a);bytes+=2;}
  }
  // Complete 2 MiB sweep once: an independently indexed reference catches aliases.
  if(delay==0){
   for(unsigned p=0;p<128;p++){l.io(0x260,p);for(unsigned o=0;o<16384;o++){l.byte(0xd0000+o,true,(p*37+o*13+(o>>8))&255);bytes++;}}
   for(unsigned p=0;p<128;p++){l.io(0x261,p);for(unsigned o=0;o<16384;o++){need(l.byte(0xd4000+o)==((p*37+o*13+(o>>8))&255),"full2MiB retention");bytes++;}}
  }
  for(unsigned s=0;s<4;s++)l.io(0x260+s,31);
  l.byte(0xd0000,true,0x5a);for(unsigned s=0;s<4;s++)need(l.byte(0xd0000+s*16384)==0x5a,"same page in multiple windows");
  l.io(0x260,12);l.byte(0xd0123,true,0xa5,true);
  // Split bytes of odd words across 16 KiB and 64 KiB boundaries; the byte
  // outside the window belongs to the global memory map.
  l.io(0x260,17);l.io(0x261,93);l.byte(0xd3fff,true,0xaa);l.byte(0xd4000,true,0x55);
  need(l.byte(0xd3fff)==0xaa&&l.byte(0xd4000)==0x55,"word split16KiB");
  l.io(0x263,127);l.byte(0xdffff,true,0xee);need(l.byte(0xe0000)==255,"global window boundary");
  for(unsigned p=128;p<256;p++){l.io(0x260,p);l.byte(0xd0000,true,0x42);l.byte(0xd0000);}
  for(unsigned base=0;base<4;base++)for(unsigned frame=0;frame<4;frame++){
   l.d.io_select=base;l.d.frame_select=frame;
   l.io(0x260+base*4+2,7);l.io(0x660+base*4+2,8); // intentional ten-bit alias
   l.io(0x25f,77);l.io(0x270,66);l.io(0x260+base*4+2,0,false);
   for(unsigned f=0xa;f<=0xf;f++)l.byte((f<<16)+0x8001);
  }
  l.d.enabled=0;l.io(0x260+4*l.d.io_select,1);l.byte(0xd0000,true,1);l.reset();
 }
 std::cout<<"{\"passed\":true,\"checks\":"<<checks<<",\"byte_cases\":"<<bytes<<",\"full_physical_bytes\":2097152,\"backend_delays\":[0,7,47]}\n";
 return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 2;}}
