# process_runner.py: Bound validation subprocesses together with their
# owned descendant group.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Bound validation subprocesses together with their owned descendant group."""
from functools import lru_cache
import os
import signal
import subprocess
import sys


@lru_cache(maxsize=512)
def sbcl_path(path):
    """Translate a filename at the boundary to native Windows SBCL."""
    if sys.platform == 'cygwin':
        name = subprocess.check_output(['cygpath', '-am', '--', str(path)],
                                       text=True).rstrip('\n')
        # SBCL parses the question mark in extended paths as a wildcard.
        # Give its pathname reader ordinary drive and UNC names.
        if name.startswith('//?/UNC/'):
            return '//' + name[8:]
        if name.startswith('//?/') and name[5:7] == ':/':
            return name[4:]
        return name
    return str(path)


def run_bounded(argv, *, timeout, **kwargs):
    """Like run(capture_output=True), with POSIX descendant cleanup on timeout.

    A child can exit while a grandchild retains its stdout/stderr pipes. Killing
    only the immediate child does not bound communicate() in that situation.
    Every invocation owns a fresh session; no unrelated process is signalled.
    """
    with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          start_new_session=(os.name == 'posix'), **kwargs) as proc:
        def stop(sig):
            try:
                if os.name == 'posix':
                    os.killpg(proc.pid, sig)
                elif proc.poll() is None:
                    proc.kill()
            except ProcessLookupError:
                pass
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            stop(signal.SIGTERM)
            try:
                stdout, stderr = proc.communicate(timeout=1)
            except subprocess.TimeoutExpired:
                stop(signal.SIGKILL)
                stdout, stderr = proc.communicate()
            finally:
                # A descendant may have closed its pipes but ignored SIGTERM.
                try:
                    stop(signal.SIGKILL)
                except PermissionError as error:
                    # Keep the timeout and captured evidence if a restricted
                    # host denies this final group signal after reaping the
                    # leader. This remains a failure, never successful cleanup.
                    note = '\ntimeout process-group cleanup: ' + str(error) + '\n'
                    if isinstance(stderr, bytes):
                        note = note.encode()
                    stderr = (stderr or note[:0]) + note
            raise subprocess.TimeoutExpired(argv, timeout, output=stdout, stderr=stderr)
        return subprocess.CompletedProcess(argv, proc.returncode, stdout, stderr)


def diagnostic_excerpt(value, limit=3000, line_limit=280):
    """Keep the initiating diagnostic and tail, never an unbounded Lisp form.

    Full subprocess streams belong in artifacts. A giant generated expression
    must not displace the exception that explains it or flood the gate log.
    Line clipping happens before selecting context, so a single huge line
    cannot exhaust the entire excerpt budget.
    """
    import re
    if isinstance(value, bytes):
        value = value.decode('utf-8', 'backslashreplace')
    lines = value.splitlines()
    if not lines:
        return ''
    clipped = [line if len(line) <= line_limit else
               line[:line_limit] + ' ... [line clipped]' for line in lines]
    error = next((i for i, line in enumerate(lines)
                  if re.search(r'error|exception|traceback|duplicate|failed', line, re.I)), 0)
    indices = sorted(set(range(min(4, len(lines)))) |
                     set(range(max(0, error-1), min(len(lines), error+5))) |
                     set(range(max(0, len(lines)-5), len(lines))))
    selected = []
    previous = -1
    for i in indices:
        if i > previous+1:
            selected.append('... [see complete diagnostic artifact]')
        selected.append(clipped[i]); previous = i
    result = '\n'.join(selected)
    if len(result) > limit:
        marker='\n... [see complete diagnostic artifact] ...\n'
        half=(limit-len(marker))//2
        result=result[:half]+marker+result[-half:]
    return result
