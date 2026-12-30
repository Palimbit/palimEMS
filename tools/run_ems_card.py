# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 rtzor (Palimbit). See LICENSE.
"""Isolated EMS RTL qualification. No production integration or hardware access."""
import argparse,json,subprocess
from pathlib import Path
from runtime import ROOT,sha,tool_environment,resolve_tool
import os

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--verilator',default=os.environ.get('VERILATOR','verilator'));p.add_argument('--make',default=os.environ.get('MAKE','make'));p.add_argument('--toolchain-bin',type=Path);p.add_argument('--verilator-root',type=Path)
    p.add_argument('--negative',choices=['alias-page','live-map']);a=p.parse_args()
    out=a.output.resolve()
    if out.exists() or not out.is_relative_to((ROOT/'build').resolve()):p.error('output must be NEW under build/')
    ENV=tool_environment(a.toolchain_bin,a.verilator_root)
    VL=resolve_tool(a.verilator,ENV);MAKE=resolve_tool(a.make,ENV)
    out.mkdir(parents=True)
    names=['rtl/palim_ems.sv','sim/ems_card_test.cpp','tools/run_ems_card.py','tools/runtime.py']
    for n in names:(out/Path(n).name).write_bytes((ROOT/n).read_bytes())
    rtl=out/'palim_ems.sv'
    if a.negative:
        s=rtl.read_text();old,new={'alias-page':('selected_page[6:0],mem_address[13:0]',"1'b0,selected_page[5:0],mem_address[13:0]"),'live-map':('output reg [20:0] ram_address','output wire [20:0] ram_address')}[a.negative]
        assert s.count(old)==1;s=s.replace(old,new)
        if a.negative=='live-map':
            s=s.replace('ram_address<=0;','').replace('ram_address<={selected_page[6:0],mem_address[13:0]};','')
            s=s.replace('integer i;',"assign ram_address={selected_page[6:0],mem_address[13:0]};\n    integer i;")
        rtl.write_text(s,encoding='utf-8')
    result={'source_sha256':{n:sha(ROOT/n) for n in names},'negative':a.negative,'compiled_RTL_sha256':sha(rtl),'steps':[],'tools':{'verilator':VL,'make':MAKE},'scope':'standalone component, no external-memory controller'}
    for n,cmd in [('verilate',[VL,'--cc','--exe','--assert','-Wall','-Wno-fatal','--top-module','palim_ems','--Mdir','obj_dir','-CFLAGS','-std=c++20 -DVL_TIME_CONTEXT'+(' -D_GLIBCXX_USE_CXX11_ABI=0' if os.name=='nt' else ''),rtl,out/'ems_card_test.cpp']),('compile',[MAKE,'-C','obj_dir','-f','Vpalim_ems.mk','-j4','OPT_FAST=-O3']),('run',[out/('obj_dir/Vpalim_ems'+('.exe' if os.name=='nt' else ''))])]:
        with (out/(n+'.log')).open('wb') as f:r=subprocess.run(list(map(str,cmd)),cwd=out,env=ENV,stdout=f,stderr=subprocess.STDOUT,timeout=300)
        result['steps'].append({'name':n,'exit_code':r.returncode,'log_sha256':sha(out/(n+'.log'))});print(n,r.returncode,flush=True)
        if r.returncode:break
    log=(out/'run.log').read_text() if (out/'run.log').exists() else ''
    result['passed']=(len(result['steps'])==3 and r.returncode==0) if not a.negative else len(result['steps'])==3 and r.returncode==2 and ({'alias-page':'accepted mapping frozen','live-map':'same-edge memory acceptance uses prior page'}[a.negative] in log)
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(log,flush=True);return int(not result['passed'])
if __name__=='__main__':raise SystemExit(main())
