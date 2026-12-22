# foam_fluid_instruction_trace.py: Optimized arm64 invocation trace. Stop
# before a controlled root call; step.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

import lldb, json, os

# Optimized arm64 invocation trace. Stop before a controlled root call; step
# invocation machinery, stepping over operand/body evaluation and unchanged
# allocation helpers. No instrumentation is inserted into the executable.
def audit(debugger, command, result, _):
    debugger.SetAsync(False)
    out=command.strip()
    target=debugger.GetSelectedTarget()
    contexts=target.FindFunctions('fintEval')
    if not contexts.GetSize():
        raise RuntimeError('no fintEval debug symbol')
    function=contexts.GetContextAtIndex(0).GetFunction()
    if not function.IsValid():
        raise RuntimeError('fintEval has no DWARF function: use a source-matched compiler linked from retained objects')
    address=function.GetStartAddress()
    bp=target.BreakpointCreateBySBAddress(address)
    process=target.LaunchSimple(None,None,os.getcwd())
    for _ in range(10000):
        thread=process.GetSelectedThread(); frame=thread.GetFrameAtIndex(0)
        info=frame.EvaluateExpression('prog')
        name=info.Dereference().GetChildMemberWithName('name').GetValueAsUnsigned()
        error=lldb.SBError()
        name=process.ReadCStringFromMemory(name,100,error) if name else ''
        ip=frame.EvaluateExpression('ip').GetValueAsUnsigned()
        tape=frame.EvaluateExpression('tape').GetValueAsUnsigned()
        raw=process.ReadUnsignedFromMemory(tape+ip,1,error)
        tag=raw if raw<44 or raw>=239 else 44+(raw-44)%39

        if name=='smoke' and tag in (78,79):
            break
        process.Continue()
        if process.GetState()!=lldb.eStateStopped: raise RuntimeError('did not reach root call')
    else: raise RuntimeError('root call not found')
    bp.SetEnabled(False)
    finish=frame.FindRegister('lr').GetValueAsUnsigned()
    rows=[]
    for _ in range(10000):
        frame=thread.GetFrameAtIndex(0); pc=frame.GetPC()
        if pc==finish: break
        instruction=target.ReadInstructions(target.ResolveLoadAddress(pc),1).GetInstructionAtIndex(0)
        op=instruction.GetMnemonic(target); args=instruction.GetOperands(target)
        fn=frame.GetFunctionName() or ''
        rows.append(dict(pc=hex(pc),function=fn,op=op,args=args))
        enter=False
        if op=='bl':
            try:
                dest=int(args.split()[0],16)
                targetfn=target.ResolveLoadAddress(dest).GetFunction().GetName() or ''
                enter=any(s in targetfn for s in ('fintRunTailChain','fintEnterTailCall',
                    'fintRunCompiledTail','fintEvalUniformCall','fintCheckTailResults'))
            except ValueError: pass
        thread.StepInstruction(not enter)
        if process.GetState()!=lldb.eStateStopped: raise RuntimeError('trace process left stop state')
    else: raise RuntimeError('trace too long')
    with open(out,'w') as stream:json.dump(rows,stream,indent=2)
    result.AppendMessage('count='+str(len(rows)))
    process.Kill()

def __lldb_init_module(debugger, _):
    debugger.HandleCommand('command script add -f foam_fluid_instruction_trace.audit audit')
