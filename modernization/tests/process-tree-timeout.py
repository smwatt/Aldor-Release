#!/usr/bin/env python3
# process-tree-timeout.py: Timeout cleanup must include grandchildren and
# retained output pipes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Timeout cleanup must include grandchildren and retained output pipes."""
import os
import signal
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded


def main():
    if os.name != 'posix':
        print('Process-tree timeout: 0 PASS / 0 FAIL / 1 SKIP (POSIX groups required)')
        return 0
    with tempfile.TemporaryDirectory(prefix='aldor-process-tree-') as directory:
        work=Path(directory)
        # The leader exits normally; its SIGTERM-ignoring child retains both
        # pipes. A delayed write proves that it did not survive the deadline.
        child='import signal,time,pathlib;signal.signal(signal.SIGTERM,signal.SIG_IGN);print("child ready",flush=True);time.sleep(2);pathlib.Path("escaped").write_text("survived")'
        parent='import subprocess,sys;subprocess.Popen([sys.executable,"-c",'+repr(child)+']);print("parent ready",flush=True)'
        start=time.monotonic()
        try:
            run_bounded([sys.executable,'-c',parent],cwd=work,text=True,timeout=0.4)
            raise AssertionError('timeout was not propagated')
        except subprocess.TimeoutExpired as error:
            assert 'parent ready' in error.output and 'child ready' in error.output
            assert time.monotonic()-start<2, 'retained pipes escaped the timeout'
        time.sleep(1)
        assert not (work/'escaped').exists(), 'grandchild survived process-group cleanup'
        result=run_bounded([sys.executable,'-c','print("ordinary completion")'],text=True,timeout=5)
        assert result.returncode==0 and result.stdout=='ordinary completion\n' and not result.stderr
        # A denied final cleanup signal must not replace the causal timeout
        # or discard the output which identifies the timed-out operation.
        real_killpg=os.killpg
        def final_signal_denied(pid, sig):
            if sig == signal.SIGKILL:
                raise PermissionError('injected post-exit signal denial')
            return real_killpg(pid, sig)
        with patch('process_runner.os.killpg', side_effect=final_signal_denied):
            try:
                run_bounded([sys.executable,'-u','-c',
                             'import time;print("timeout evidence");time.sleep(5)'],
                            text=True,timeout=0.2)
                raise AssertionError('denied cleanup was reported as success')
            except subprocess.TimeoutExpired as error:
                assert 'timeout evidence' in error.output
                assert 'injected post-exit signal denial' in error.stderr
    print('Process-tree timeout: 5 PASS / 0 FAIL / 0 SKIP')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
