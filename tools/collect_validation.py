# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 rtzor (Palimbit). See LICENSE.
"""Collect bounded standalone results; never reads DOS/ROM/media inputs."""
import argparse,json,shutil
from pathlib import Path
from runtime import ROOT,sha

def main():
    p=argparse.ArgumentParser()
    for flag in ('unit','negative-alias','negative-map','fit-e22','fit-e55'):
        p.add_argument('--'+flag,type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve()
    if out.exists() or not out.is_relative_to(ROOT/'evidence'):p.error('output must be new under evidence/')
    results={};inputs={};copies=[]
    for name,attr in [('unit','unit'),('negative-alias','negative_alias'),('negative-map','negative_map'),('fit-e22','fit_e22'),('fit-e55','fit_e55')]:
        run=getattr(a,attr).resolve()
        if not run.is_relative_to((ROOT/'build').resolve()):p.error('input must be under build/')
        result=json.loads((run/'result.json').read_text())
        if not result.get('passed'):p.error('failed result: '+name)
        for file,digest in result['source_sha256'].items():
            if sha(ROOT/file)!=digest:p.error('source changed since test: '+file)
            inputs[file]=digest
        for step in result['steps']:
            if sha(run/(step['name']+'.log'))!=step['log_sha256']:p.error('log changed: '+name)
        if name.startswith('fit'):
            if not result.get('internal_timing_passed'):p.error('internal timing failed: '+name)
            copies.extend((run/file,Path(name)/file) for file in ('internal-timing.txt','reports/probe.fit.summary','probe.qsf','probe.sdc','timing.tcl'))
        else:
            copies.append((run/'run.log',Path(name)/'run.log'))
        result['source_result_sha256']=sha(run/'result.json')
        if 'tools' in result:result['tools']={k:Path(v).name for k,v in result['tools'].items()}
        results[name]=result
    out.mkdir(parents=True)
    for src,dst in copies:
        target=out/dst;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,target)
    summary={'schema':'palimems-standalone-validation-v1','date':'2026-10-28','passed':True,'source_sha256':inputs,'results':results,'DOS_reexecuted':False,'backing_RAM_included':False,'board_programmed':False,'ARM_firmware_changed':False,'flash_written':False,'source_consumer_changed':False}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    hashes={str(f.relative_to(out).as_posix()):sha(f) for f in sorted(out.rglob('*')) if f.is_file()}
    (out/'SHA256.json').write_text(json.dumps(hashes,indent=2)+'\n')
    print(json.dumps({'passed':True,'files':len(hashes),'output':str(out)}))

if __name__=='__main__':main()
