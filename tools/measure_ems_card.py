# SPDX-License-Identifier: GPL-2.0-or-later
# Measurement flow follows the existing GPL2+ measure_xebec.py laboratory.
"""48MHz isolated EMS fitter, all interfaces visible; excludes shared backing RAM."""
import argparse,json,re,shutil,subprocess
from pathlib import Path
from runtime import ROOT,sha
import os

def main():
    p=argparse.ArgumentParser();p.add_argument('--quartus-bin',type=Path,default=Path(os.environ.get('QUARTUS_BIN','/opt/intelFPGA_lite/21.1/quartus/bin')));p.add_argument('--output',type=Path,required=True);p.add_argument('--device',choices=['EP4CE22F17C8','EP4CE55F23C8'],required=True);a=p.parse_args()
    out=a.output.resolve()
    if out.exists() or not out.is_relative_to((ROOT/'build').resolve()):p.error('output must be NEW under build/')
    QB=a.quartus_bin.resolve();suffix='.exe' if os.name=='nt' else ''
    for tool in ['quartus_map','quartus_fit','quartus_sta']:
        if not (QB/(tool+suffix)).is_file():p.error('missing Quartus tool: '+tool)
    out.mkdir(parents=True)
    names=['rtl/palim_ems.sv','tools/measure_ems_card.py','tools/runtime.py']
    for n in names:shutil.copyfile(ROOT/n,out/Path(n).name)
    rtl=(ROOT/names[0]).read_text();ports=re.findall(r'\b(?:input|output)\s+(?:wire|reg)\s+(?:\[[^]]+\]\s*)?(\w+)',rtl)+['reset','enabled','io_select']
    q=f'''set_global_assignment -name FAMILY "Cyclone IV E"
set_global_assignment -name DEVICE {a.device}
set_global_assignment -name TOP_LEVEL_ENTITY palim_ems
set_global_assignment -name PROJECT_OUTPUT_DIRECTORY reports
set_global_assignment -name NUM_PARALLEL_PROCESSORS 2
set_global_assignment -name SEED 1
set_global_assignment -name SYSTEMVERILOG_FILE palim_ems.sv
set_global_assignment -name SDC_FILE probe.sdc
set_global_assignment -name VERILOG_MACRO "SYNTHESIS=1"
'''+''.join(f'set_instance_assignment -name VIRTUAL_PIN ON -to "{n}*"\n' for n in ports if n!='clk')
    (out/'probe.qsf').write_text(q);(out/'probe.qpf').write_text('PROJECT_REVISION = "probe"\n')
    (out/'probe.sdc').write_text('create_clock -name service -period 20.833333 [get_ports clk]\nderive_clock_uncertainty\n')
    (out/'timing.tcl').write_text('''project_open probe
create_timing_netlist
read_sdc
set fd [open internal-timing.txt w]
foreach_in_collection op [get_available_operating_conditions] {
 set_operating_conditions $op
 update_timing_netlist
 puts $fd "CORNER $op"
 foreach typ {setup hold} {
  foreach_in_collection path [get_timing_paths -$typ -from_clock service -to_clock service -npaths 1] {
   puts $fd "$typ [get_path_info -slack $path]"
  }
 }
}
close $fd
delete_timing_netlist
project_close
''')
    result={'device':a.device,'source_sha256':{n:sha(ROOT/n) for n in names},'steps':[],'virtual_pins':True,'clock_MHz':48,'scope':'standalone, not complete-machine area','backing_RAM_included':False,'board_programmed':False}
    for n,cmd in [('map',[QB/('quartus_map'+suffix),'probe']),('fit',[QB/('quartus_fit'+suffix),'probe']),('timing',[QB/('quartus_sta'+suffix),'-t','timing.tcl'])]:
        with (out/(n+'.log')).open('wb') as f:r=subprocess.run(list(map(str,cmd)),cwd=out,stdout=f,stderr=subprocess.STDOUT,timeout=600)
        result['steps'].append({'name':n,'exit_code':r.returncode,'log_sha256':sha(out/(n+'.log'))});print(a.device,n,r.returncode,flush=True)
        if r.returncode:break
    result['passed']=len(result['steps'])==3 and r.returncode==0
    if result['passed']:
        summary=(out/'reports/probe.fit.summary').read_text(encoding='cp1252');print(summary,flush=True)
        result['LE']=int(re.search(r'Total logic elements\s*:\s*([\d,]+)',summary)[1].replace(',',''))
        values=re.findall(r'(?:setup|hold) ([-\d.]+)',(out/'internal-timing.txt').read_text());result['internal_timing_passed']=len(values)==6 and all(float(v)>=0 for v in values)
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');return int(not (result['passed'] and result.get('internal_timing_passed',False)))
if __name__=='__main__':raise SystemExit(main())
