#!/usr/bin/env python3
# hosted-link.py: Link real AO archive dependencies and prepare SBCL/Guile
# definition loading.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Link real AO archive dependencies and prepare SBCL/Guile definition loading.

This source-tree driver never schedules library initialization. It loads the
resolved definitions, then calls only the existing client initializer.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

# The source linker is also loaded through importlib by test clients.
sys.path.insert(0, str(Path(__file__).resolve().parent/"modernization"))
from process_runner import diagnostic_excerpt, sbcl_path


class LinkError(RuntimeError):
    pass


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def identity(declaration):
    return declaration['protocol'], declaration['identity']


def loader_identity(metadata):
    # Unit identity comes from actual exported declarations, never its path.
    initializers=sorted(metadata['initializers'])
    exports=sorted(identity(d) for d in metadata['globals'] if d['direction']=='export')
    if not initializers and not exports: raise LinkError('AO unit has no exported identity')
    return json.dumps(['Init',initializers] if initializers else ['Exports',exports],separators=(',',':'))


def components(graph):
    """Deterministic Tarjan components, dependencies before importers."""
    index, stack, active, numbers, low, result = 0, [], set(), {}, {}, []
    def visit(node):
        nonlocal index
        numbers[node] = low[node] = index; index += 1
        stack.append(node); active.add(node)
        for target in sorted(graph[node]):
            if target not in numbers:
                visit(target); low[node] = min(low[node], low[target])
            elif target in active:
                low[node] = min(low[node], numbers[target])
        if low[node] == numbers[node]:
            group = []
            while True:
                target = stack.pop(); active.remove(target); group.append(target)
                if target == node: break
            result.append(sorted(group))
    for node in sorted(graph):
        if node not in numbers: visit(node)
    return result


class HostedLinker:
    def __init__(self, root, source=None, cache=None):
        self.root = Path(root).resolve()
        self.source = Path(source or Path(__file__).parent).resolve()
        self.cache = Path(cache or tempfile.mkdtemp(prefix='aldor-hosted-link-')).resolve()
        self.cache.mkdir(parents=True, exist_ok=True)
        self.compiler = self.root/'bin/aldor'
        self.compiler_library = self.root/'lib/libascomp.a'
        reader=shutil.which('ar')
        if not reader: raise LinkError('Archive reader ar is unavailable')
        self.archiver=Path(reader).resolve()
        self.commands = []
        for path in [self.compiler, self.compiler_library, self.root/'.aldor-build-profile']:
            if not path.is_file(): raise LinkError('Required build artifact/provenance missing: '+str(path))
        self.build_profile = (self.root/'.aldor-build-profile').read_text()
        self.compiler_hash = digest(self.compiler)
        self.config = self.root/'include/aldor.conf'
        self.compiler_inputs = dict(sha256=self.compiler_hash,
            library_sha256=digest(self.compiler_library), config_sha256=digest(self.config))
        self.helper = self._helper()
        self._check_compiler(self.compiler_inputs, self.build_profile, 'while constructing hosted linker')

    def run(self, argv, cwd, label, timeout=180):
        argv = list(map(str, argv)); cwd = Path(cwd)
        result = subprocess.run(argv, cwd=cwd, env=dict(os.environ, ALDORROOT=str(self.root)),
                                capture_output=True, timeout=timeout)
        (cwd/(label+'.stdout')).write_bytes(result.stdout)
        (cwd/(label+'.stderr')).write_bytes(result.stderr)
        self.commands.append(dict(argv=argv, cwd=str(cwd), exit=result.returncode))
        if result.returncode:
            detail=diagnostic_excerpt(result.stdout+result.stderr)
            raise LinkError(f'{label} failed ({result.returncode}); diagnostics in {cwd}:\n{detail}')
        return result.stdout

    def _check_compiler(self, compiler, build_profile, context):
        if (compiler['sha256'] != digest(self.compiler) or
                compiler['library_sha256'] != digest(self.compiler_library) or
                compiler['config_sha256'] != digest(self.config) or
                build_profile != (self.root/'.aldor-build-profile').read_text()):
            raise LinkError('Compiler/build profile changed '+context)

    def _helper(self):
        src=self.source/'modernization/hosted-ao-interface.cpp'
        self.helper_source_hash=digest(src)
        cxx=shlex.split(os.environ.get('HOST_CXX','c++'))
        boxing=re.search(r'^boxing=([12])$',self.build_profile,re.M)
        if not boxing: raise LinkError('Missing native boxing build profile')
        target_flags=['-DFOAM_BOX_REP='+boxing[1]]
        tool=shutil.which(cxx[0])
        if not tool: raise LinkError('AO interface C++ compiler unavailable: '+cxx[0])
        # The reader consumes inline layouts and type/selector definitions from
        # headers too. A library/source-only key could reuse a different ABI.
        headers={str(p):digest(p) for directory in (self.source/'aldor/src',self.root/'include')
                 for p in sorted(directory.iterdir())
                 if p.is_file() and p.suffix in ('.h','.hpp','.inc','.def')}
        inputs=dict(schema='aldor-hosted-interface-build-v1',source=digest(src),library=self.compiler_inputs['library_sha256'],
                    headers=headers,cxx=cxx,target_flags=target_flags,build_profile=self.build_profile,
                    config=self.compiler_inputs['config_sha256'],cxx_sha256=digest(Path(tool).resolve()),
                    environment={name:os.environ.get(name,'') for name in
                        ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','SDKROOT',
                         'MACOSX_DEPLOYMENT_TARGET','DEVELOPER_DIR')})
        key=hashlib.sha256(json.dumps(inputs,sort_keys=True).encode()).hexdigest()
        self.helper_inputs_hash=key
        directory=self.cache/('interface-'+key); directory.mkdir(exist_ok=True)
        executable=directory/'hosted-ao-interface'
        receipt=directory/'build.json'
        committed=executable.is_file() and receipt.is_file()
        if committed:
            try: recorded=json.loads(receipt.read_text())
            except (ValueError,UnicodeError) as error:
                raise LinkError('Invalid cached AO interface provenance: '+str(receipt)) from error
            if recorded.get('inputs')!=inputs or recorded.get('sha256')!=digest(executable):
                raise LinkError('Changed/incompatible AO interface cache: '+str(directory))
        if not committed:
            # Write/link in a private directory before publishing the cache entry.
            work=Path(tempfile.mkdtemp(prefix='build-',dir=directory))
            self.run(cxx+target_flags+[
                '-std=c++20','-I'+str(self.source/'aldor/src'),'-I'+str(self.root/'include'),
                src,self.compiler_library,'-lm','-lz','-o',work/'helper'],work,'compile-interface')
            self._check_compiler(self.compiler_inputs, self.build_profile, 'while compiling AO interface')
            if digest(src)!=self.helper_source_hash or headers != {path:digest(path) for path in headers}:
                raise LinkError('AO interface source/headers changed during compilation')
            if executable.exists():
                shutil.copy2(executable,work/'uncommitted-prior-helper')
            os.replace(work/'helper',executable)
            temporary=directory/('build.tmp-'+str(os.getpid()))
            write_json(temporary,dict(inputs=inputs,sha256=digest(executable)))
            os.replace(temporary,receipt)
        self.helper_hash=digest(executable)
        return executable

    def interface(self, ao):
        ao=Path(ao).resolve(); key=digest(ao)
        directory=self.cache/('ao-'+key); directory.mkdir(exist_ok=True)
        interface_key=hashlib.sha256((self.helper_hash+self.helper_inputs_hash).encode()).hexdigest()
        report=directory/(interface_key+'.json')
        if not report.exists():
            data=self.run([self.helper,ao],directory,'read-interface')
            try: result=json.loads(data)
            except (ValueError,UnicodeError) as error: raise LinkError('Invalid AO interface output: '+str(ao)) from error
            tmp=directory/(interface_key+'.tmp-'+str(os.getpid()));write_json(tmp,result);os.replace(tmp,report)
        try: result=json.loads(report.read_text())
        except (ValueError,UnicodeError) as error:
            raise LinkError('Invalid cached AO interface: '+str(report)) from error
        if (not isinstance(result,dict) or result.get('schema')!='aldor-hosted-ao-interface-v1'
                or not isinstance(result.get('globals'),list) or not isinstance(result.get('library'),dict)):
            raise LinkError('Invalid cached AO interface schema: '+str(report))
        # The source-matched compiler reader validates the format and target
        # requirement. Use its supported minor, rather than a second AO table.
        library=result['library']
        minor=library.get('version_minor')
        maximum=library.get('reader_maximum_minor')
        if (library.get('version_major')!=29 or not isinstance(minor,int) or
                not isinstance(maximum,int) or not 0<=minor<=maximum):
            raise LinkError('Unsupported AO version in '+str(ao))
        return result

    def _profile(self, archive):
        # Older AO has no target requirement. AO29.7 requirements are checked
        # by the compiler reader; the installed build profile remains necessary
        # for selecting matching unchanged runtime and archive components.
        # Associate existing world stamps where present; do not invent AO facts.
        for parent in [archive.parent, *archive.parent.parents]:
            stamp=parent/'.aldor-build-profile'
            if stamp.is_file():
                value=stamp.read_text()
                if value!=self.build_profile:
                    raise LinkError('Incompatible archive build profile: '+str(archive)+' ('+str(stamp)+')')
                return dict(path=str(stamp),sha256=digest(stamp),value=value)
        return dict(status='not-recorded; only AO schema and declarations verified')

    def archive(self, path):
        path=Path(path).resolve(); sha=digest(path); profile=self._profile(path)
        directory=self.cache/('archive-'+sha); directory.mkdir(exist_ok=True)
        names=self.run([self.archiver,'t',path],directory,'list-members').decode('utf-8').splitlines()
        names=[name for name in names if name.endswith('.ao')]
        if len(set(names))!=len(names): raise LinkError('Duplicate AO member names: '+str(path))
        result=[]
        for name in names:
            if Path(name).name!=name or name in ('.','..'):
                raise LinkError('Unsafe archive member name: '+repr(name))
            target=directory/name
            payload=self.run([self.archiver,'p',path,name],directory,'extract-'+name)
            if target.exists() and target.read_bytes()!=payload:
                raise LinkError('Cached AO member differs from archive: '+str(target))
            if not target.exists(): target.write_bytes(payload)
            metadata=self.interface(target)
            result.append(dict(id=str(path)+'::'+name,archive=str(path),archive_sha256=sha,
                               member=name,sha256=digest(target),ao=str(target),profile=profile,
                               loader_id=loader_identity(metadata),interface=metadata))
        return result

    @staticmethod
    def compatible(required, provided, consumer, provider):
        if required['protocol']=='Init':
            if required['carrier']!='Clos' or provided['carrier']!='Clos':
                raise LinkError('Initializer must have Clos carrier: '+str(identity(required)))
            signature=provided.get('signature')
            if signature and (signature['parameters'] or signature['result_carrier']!='NOp'):
                raise LinkError('Initializer must take zero arguments and return NOp: '+str(identity(required)))
        # Local format numbers cannot be compared across units. Word/Arb are
        # deliberate transport boundaries, not evidence of exact type identity.
        a,b=required['carrier'],provided['carrier']
        if a!=b and not {a,b}&{'Word','Arb'}:
            raise LinkError(f'Incompatible global carrier {identity(required)}: {a} in {consumer}, {b} in {provider}')

    def resolve(self, client, archives=None, runtime_archive=None):
        self._check_compiler(self.compiler_inputs, self.build_profile, 'before dependency resolution')
        client=Path(client).resolve()
        paths=[Path(runtime_archive or self.root/'lib/libfoam.al').resolve(),
               *[Path(p).resolve() for p in (archives if archives is not None else [self.root/'lib/libaxllib.al'])]]
        if len(set(paths))!=len(paths): raise LinkError('Archive specified more than once')
        modules=[module for path in paths for module in self.archive(path)]
        metadata=self.interface(client)
        main=dict(id='client::'+str(client),archive=None,archive_sha256=None,member=client.name,
                  sha256=digest(client),ao=str(client),profile=self._profile(client),
                  loader_id=loader_identity(metadata),interface=metadata)
        modules.append(main);byid={m['id']:m for m in modules};exports={}
        for module in modules:
            for decl in module['interface']['globals']:
                if decl['direction']=='export' and decl['protocol'] in ('Foam','Init'):
                    exports.setdefault(identity(decl),[]).append((module['id'],decl))
        def provider(key,chain):
            found=exports.get(key,[])
            if len(found)!=1:
                reason='Missing' if not found else 'Ambiguous'
                names=', '.join(x[0] for x in found)
                raise LinkError(f'{reason} provider for {key}; required by {" -> ".join(chain)}'+(': '+names if names else ''))
            return found[0]
        if len(metadata['initializers'])!=1: raise LinkError('Client must export exactly one actual Init declaration')
        entry=next(d for d in metadata['globals'] if d['direction']=='export' and identity(d)==('Init',metadata['initializers'][0]))
        self.compatible(entry,entry,main['id'],main['id'])
        runtime_id,runtime_decl=provider(('Init','runtime'),[main['id'],'host runtime bootstrap'])
        self.compatible(runtime_decl,runtime_decl,runtime_id,runtime_id)
        graph={};edges=[];external=[]
        def visit(module_id,chain):
            if module_id in graph:return
            graph[module_id]=set()
            for decl in byid[module_id]['interface']['globals']:
                if decl['direction']!='import':continue
                if decl['protocol'] not in ('Foam','Init'):
                    external.append(dict(module=module_id,declaration=decl));continue
                owner,definition=provider(identity(decl),chain+[module_id])
                self.compatible(decl,definition,module_id,owner)
                graph[module_id].add(owner)
                edges.append(dict(consumer=module_id,provider=owner,identity=list(identity(decl)),consumer_global=decl['index']))
                visit(owner,chain+[module_id])
        visit(runtime_id,[]);visit(main['id'],[])
        groups=components(graph)
        order=[runtime_id]+[x for group in groups for x in group if x not in (runtime_id,main['id'])]+[main['id']]
        self._check_compiler(self.compiler_inputs, self.build_profile, 'during dependency resolution')
        return dict(schema='aldor-hosted-link-v1',compiler=dict(path=str(self.compiler),sha256=self.compiler_hash,
                    library_sha256=digest(self.compiler_library),config_sha256=digest(self.config)),build_profile=self.build_profile,
                    metadata_helper=dict(path=str(self.helper),sha256=self.helper_hash,source_sha256=self.helper_source_hash,
                                         inputs_sha256=self.helper_inputs_hash),
                    archive_reader=dict(path=str(self.archiver),sha256=digest(self.archiver)),
                    client=main['id'],entry_identity=metadata['initializers'][0],runtime=runtime_id,
                    discovered=modules,selected=order,components=groups,edges=edges,external_imports=external,
                    qualification='AO does not record original compiler, target or optimization profile; available world stamps, actual AO declarations and all input hashes are retained')

    def prepare(self, plan, host, out, record_mode='structural', execution='source', optimizer_profile=None):
        if host not in ('SBCL','Guile') or record_mode not in ('structural','typed') or execution not in ('source','compiled'):
            raise LinkError('Unsupported hosted selection')
        if optimizer_profile not in (None, 'modern', 'historical'):
            raise LinkError('Unsupported hosted optimizer profile')
        optimizer_flags = ([] if optimizer_profile is None else
            ['-Qscalar-emit', '-Qcfold-new', '-Qpeep-new'] if optimizer_profile == 'modern' else
            ['-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new'])
        out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
        if (plan['compiler']['sha256']!=digest(self.compiler) or
                plan['compiler']['library_sha256']!=digest(self.compiler_library) or
                plan['compiler']['config_sha256']!=digest(self.config) or
                plan['build_profile']!=(self.root/'.aldor-build-profile').read_text()):
            raise LinkError('Compiler/build profile changed after dependency resolution')
        ext,target,kernel,adapter=('lsp','common','foam_l.lsp','foam_l_loader.lsp') if host=='SBCL' else ('scm','scheme','foam_s.scm','foam_s_loader.scm')
        modules={m['id']:m for m in plan['discovered']};loaded=[]
        for number,key in enumerate(plan['selected']):
            module=modules[key];ao=Path(module['ao'])
            if digest(ao)!=module['sha256']:raise LinkError('AO changed after resolution: '+str(ao))
            if module['archive'] and digest(module['archive'])!=module['archive_sha256']:
                raise LinkError('Archive changed after resolution: '+module['archive'])
            inputs=dict(compiler=plan['compiler'],ao_sha256=module['sha256'],host=host,records=record_mode)
            if optimizer_profile is not None:
                inputs['optimizer_profile'] = optimizer_profile
            cache_key=hashlib.sha256(json.dumps(inputs,sort_keys=True).encode()).hexdigest()
            work=self.cache/('lowered-'+cache_key);work.mkdir(exist_ok=True);code=work/('module.'+ext)
            stamp=work/'lowering.json'
            if stamp.exists():
                recorded=json.loads(stamp.read_text())
                if recorded['inputs']!=inputs or not code.exists() or digest(code)!=recorded['source_sha256']:
                    raise LinkError('Changed/incompatible generated-code cache: '+str(work))
            else:
                self.run([self.compiler,'-Nfile='+str(self.config),'-Q0',*optimizer_flags,'-S'+target,
                          '-Srecords='+record_mode,'-Flsp='+str(code),ao],work,'lower')
                self._check_compiler(plan['compiler'], plan['build_profile'], 'during hosted lowering')
                write_json(stamp,dict(inputs=inputs,source_sha256=digest(code)))
            loaded.append(dict(id=key,loader_id=module['loader_id'],ao_sha256=module['sha256'],source=str(code),source_sha256=digest(code),
                               fingerprint=module['sha256']))
        self._check_compiler(plan['compiler'], plan['build_profile'], 'during hosted preparation')
        kernel_path=self.root/'lib'/kernel
        adapter_path=self.root/'lib'/adapter
        if not adapter_path.is_file():
            raise LinkError('Installed hosted loader adapter missing: '+str(adapter_path))
        if digest(adapter_path)!=digest(self.source/'aldor/lib/libfoam'/adapter):
            raise LinkError('Installed hosted loader adapter does not match source: '+str(adapter_path))
        companions=['foam_l_records.lsp','foam_l_primitives.lsp','foam_l_fma_exact_finite.lsp'] if host=='SBCL' else ['foam_s_records.scm','foam_s_primitives.scm','foam_s_legacy.scm']
        runtime_files={str(p):digest(p) for p in [kernel_path,*[self.root/'lib'/x for x in companions],adapter_path]}
        profile_inputs=dict(compiler=self.compiler_hash,build=self.build_profile,records=record_mode,host=host,
                  runtime={Path(path).name:value for path,value in runtime_files.items()})
        if optimizer_profile is not None:
            profile_inputs['optimizer_profile'] = optimizer_profile
        profile=hashlib.sha256(json.dumps(profile_inputs,sort_keys=True).encode()).hexdigest()
        result=dict(plan=plan,host=host,record_mode=record_mode,execution=execution,profile=profile,kernel=str(kernel_path),adapter=str(adapter_path),runtime_files=runtime_files,modules=loaded,
                    optimizer_profile=optimizer_profile,optimizer_flags=optimizer_flags)
        write_json(out/'manifest.json',result);write_json(out/'commands.json',self.commands)
        return result

    def execute(self, prepared, driver, *, sbcl_heap_mb=4096):
        plan=prepared['plan']
        if (digest(self.compiler)!=plan['compiler']['sha256'] or
                digest(self.compiler_library)!=plan['compiler']['library_sha256'] or
                digest(self.config)!=plan['compiler']['config_sha256'] or
                (self.root/'.aldor-build-profile').read_text()!=plan['build_profile']):
            raise LinkError('Compiler/build profile changed before host execution')
        for path,value in prepared['runtime_files'].items():
            if digest(path)!=value:raise LinkError('Hosted runtime/adapter changed: '+path)
        for module in prepared['modules']:
            if digest(module['source'])!=module['source_sha256']:
                raise LinkError('Generated hosted source changed: '+module['source'])
        for module in plan['discovered']:
            if module['id'] not in plan['selected']:continue
            if digest(module['ao'])!=module['sha256']:
                raise LinkError('AO changed before host execution: '+module['ao'])
            if module['archive'] and digest(module['archive'])!=module['archive_sha256']:
                raise LinkError('Archive changed before host execution: '+module['archive'])
        driver=Path(driver).resolve()
        # Keep the previous real-library loader's heap reservation. In
        # particular MachineNew's generated typed definitions can exceed the
        # SBCL default while compiling, in source as well as compiled mode.
        if prepared['host']=='SBCL':
            # The child runs in driver.parent. Windows SBCL can reject
            # the absolute script name in deeply nested build directories.
            script=driver.name if sys.platform=='cygwin' else driver
            command=['sbcl','--dynamic-space-size',str(sbcl_heap_mb),
                     '--noinform','--no-userinit','--no-sysinit','--script',script]
        else:
            command=['guile','--no-auto-compile','-s',driver]
        output = self.run(command,driver.parent,'execute',timeout=600)
        self._check_compiler(plan['compiler'], plan['build_profile'], 'during host execution')
        for path,value in prepared['runtime_files'].items():
            if digest(path)!=value:raise LinkError('Hosted runtime/adapter changed during execution: '+path)
        for module in prepared['modules']:
            if digest(module['source'])!=module['source_sha256']:
                raise LinkError('Generated hosted source changed during execution: '+module['source'])
        for module in plan['discovered']:
            if module['id'] not in plan['selected']:continue
            if digest(module['ao'])!=module['sha256']:
                raise LinkError('AO changed during host execution: '+module['ao'])
            if module['archive'] and digest(module['archive'])!=module['archive_sha256']:
                raise LinkError('Archive changed during host execution: '+module['archive'])
        diagnostics = (driver.parent/'execute.stderr').read_text(errors='backslashreplace')
        if (os.environ.get('ALDOR_HOSTED_REQUIRE_QUIET') == '1' and
                re.search(r'(?im)^(?:;+.*(?:warning:|caught.*WARNING)|WARNING:)', diagnostics)):
            raise LinkError('Unexpected hosted compiler warning; see '+str(driver.parent/'execute.stderr'))
        return output

    @staticmethod
    def driver(prepared, out, postlude='', check_void=False):
        """Postlude is caller-owned host assertions, never dependency discovery."""
        out=Path(out);host=prepared['host'];profile=prepared['profile']
        def q(value):
            # Host strings accept literal Unicode/newlines; quote slash/quote only.
            return '"'+str(value).replace('\\','\\\\').replace('"','\\"')+'"'
        filename=sbcl_path if host=='SBCL' else str
        statements=['(load '+q(filename(prepared['kernel']))+')',
                    '(load '+q(filename(prepared['adapter']))+')']
        if host=='SBCL':statements+=['(in-package "FOAM-USER")']
        if host=='Guile':
            declared=sorted({'|G-'+decl['identity']+'|' for module in prepared['plan']['discovered']
                if module['id'] in prepared['plan']['selected'] for decl in module['interface']['globals']
                if decl['direction']=='export' and decl['protocol'] in ('Foam','Init')})
            statements.append('(|FoamHostedDeclare| (list '+' '.join(q(name) for name in declared)+'))')
        for m in prepared['modules']:
            statements.append('(|FoamHostedLoad| '+' '.join(q(x) for x in [m['loader_id'],m['fingerprint'],filename(m['source']),prepared['execution'],profile])+')')
        client=next(m['loader_id'] for m in prepared['modules'] if m['id']==prepared['plan']['client'])
        symbol='G-'+prepared['plan']['entry_identity']
        # gl0Id(FOAM_Glo) maps the actual declared identity to G-<identity>.
        # Guile's production reader retains the emitted vertical bars in the
        # symbol name; CL uses them as case-preserving reader delimiters.
        if host=='Guile' and any(c in symbol for c in '|\\'):
            raise LinkError('Unsupported Scheme initializer spelling: '+repr(symbol))
        get='(symbol-value (intern '+q(symbol)+' "FOAM-USER"))' if host=='SBCL' else '(module-ref (current-module) (string->symbol '+q('|'+symbol+'|')+'))'
        invoke='(|CCall| '+get+')'
        if check_void:
            invoke=('(assert (null (multiple-value-list '+invoke+')))' if host=='SBCL' else
                    '(call-with-values (lambda () '+invoke+') '
                    '(lambda values (unless (null? values) (error "initializer values" values))))')
        statements.append('(|FoamHostedEntry| '+q(client)+' (lambda () '+invoke+'))')
        if postlude:statements.append(postlude)
        statements.append('(format t "HOSTED INIT PASS~%")' if host=='SBCL' else '(display "HOSTED INIT PASS\\n")')
        path=out/('driver.lsp' if host=='SBCL' else 'driver.scm');path.write_text('\n'.join(statements)+'\n');return path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('client',type=Path);parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--archive',type=Path,action='append');parser.add_argument('--runtime-archive',type=Path)
    parser.add_argument('--host',choices=['SBCL','Guile'],required=True)
    parser.add_argument('--records',choices=['structural','typed'],default='structural')
    parser.add_argument('--execution',choices=['source','compiled'],default='source')
    parser.add_argument('--optimizer-profile',choices=['modern','historical'])
    parser.add_argument('--out',type=Path,required=True);parser.add_argument('--cache',type=Path)
    parser.add_argument('--run',action='store_true');args=parser.parse_args()
    try:
        linker=HostedLinker(args.root,cache=args.cache)
        plan=linker.resolve(args.client,args.archive,args.runtime_archive)
        prepared=linker.prepare(plan,args.host,args.out,args.records,args.execution,args.optimizer_profile)
        driver=linker.driver(prepared,args.out.resolve())
        if args.run:
            linker.execute(prepared,driver)
        write_json(args.out/'commands.json',linker.commands)
        count=sum(m['archive'] is not None for m in plan['discovered'] if m['id'] in plan['selected'])
        print(f'Hosted link: {len(plan["selected"])} selected modules ({count} archive members); manifest {args.out/"manifest.json"}')
        return 0
    except (LinkError,OSError,subprocess.SubprocessError) as error:
        print('Hosted link FAIL: '+str(error),file=sys.stderr);return 1


if __name__=='__main__':raise SystemExit(main())
