# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 rtzor (Palimbit). See LICENSE.
"""Local tool discovery; no CPU, board, firmware or network dependencies."""
import hashlib,os,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def tool_environment(toolchain_bin=None,verilator_root=None):
    env=dict(os.environ)
    if toolchain_bin:
        toolchain_bin=toolchain_bin.resolve()
        bins=[str(toolchain_bin)]
        # MSYS2 Make recipes also need its POSIX shell, not only the compiler.
        msys_shell=toolchain_bin.parent.parent/'usr/bin'
        if os.name=='nt' and msys_shell.is_dir():bins.append(str(msys_shell))
        env['PATH']=os.pathsep.join(bins+[env.get('PATH','')])
    if verilator_root:env['VERILATOR_ROOT']=verilator_root.resolve().as_posix()
    return env
def resolve_tool(name,env):
    path=shutil.which(str(name),path=env.get('PATH'))
    if not path:raise SystemExit('Tool unavailable: '+str(name))
    return str(Path(path).resolve())
