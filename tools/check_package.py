# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 rtzor (Palimbit). See LICENSE.
"""Check the standalone export's immutable inputs and licence boundaries."""
import json
from runtime import ROOT,sha
import rename_record

def main():
    origin=json.loads((ROOT/'verification/origin.json').read_text())
    maintenance=json.loads((ROOT/'verification/maintenance-20261112.json').read_text(encoding='utf-8'))['changes']
    renamed=rename_record.load();rename_record.verify(renamed)
    checked=0
    for item in origin['files']:
        if item.get('transformation')=='byte-identical':
            expected=item['sha256'];change=maintenance.get(item['destination_path'])
            if change:
                if change['before_sha256']!=expected:raise SystemExit('Historical intake chain changed')
                expected=change['after_sha256']
            current,expected=rename_record.follow(item['destination_path'],expected,renamed)
            path=ROOT/current
            if sha(path)!=expected:raise SystemExit('Origin hash mismatch: '+str(path))
            checked+=1
    for folder,suffix in [('rtl','.sv'),('sim','.cpp'),('sim','.asm'),('tools','.py')]:
        for path in (ROOT/folder).glob('*'+suffix):
            expected='GPL-2.0-or-later' if path.name=='measure_ems_card.py' else 'GPL-3.0-or-later'
            if 'SPDX-License-Identifier: '+expected not in path.read_text().splitlines()[0]:
                raise SystemExit('Unexpected licence header: '+str(path))
    blocked={'.rom','.img','.rbf','.sof','.bin','.exe','.com','.sys','.zip','.pdf'}
    for manifest in (ROOT/'evidence').glob('*/SHA256.json'):
        for name,digest in json.loads(manifest.read_text()).items():
            if sha(manifest.parent/name)!=digest:raise SystemExit('Evidence hash mismatch: '+name)
    for path in ROOT.rglob('*'):
        relative=path.relative_to(ROOT)
        if relative.parts[0] in ('.git','.dide','build','private'):continue
        if path.is_file() and path.suffix.lower() in blocked:raise SystemExit('Private/binary payload: '+str(relative))
    print(json.dumps({'passed':True,'immutable_origin_files':checked,'identifier_rename':rename_record.verify(renamed),'private_payloads':False}))

if __name__=='__main__':main()
