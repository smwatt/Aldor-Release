#!/usr/bin/env python3
# ao-format-sizes.py: Archive-wide v29 sizes and sampled real-reader warm-
# cache timings.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Archive-wide v29 sizes and sampled real-reader warm-cache timings."""
import argparse,json,struct,subprocess
from pathlib import Path

def members(data):
    if data.startswith(b'ALDOAO'):yield '',data;return
    if not data.startswith(b'!<arch>\n'):raise ValueError('invalid archive')
    pos=8
    while pos<len(data):
        h=data[pos:pos+60]
        if len(h)!=60 or h[58:]!=b'`\n':raise ValueError('bad member header')
        size=int(h[48:58]); payload=data[pos+60:pos+60+size];name=h[:16].decode().strip()
        if len(payload)!=size:raise ValueError('truncated member')
        if name.startswith('#1/'):
            n=int(name[3:]);name=payload[:n].rstrip(b'\0').decode();payload=payload[n:]
        else:name=name.rstrip('/')
        if payload.startswith(b'ALDOAO'):yield name,payload
        pos+=60+size+(size%2)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('root',type=Path);ap.add_argument('benchmark',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
    a.output.mkdir(parents=True,exist_ok=True);rows=[]
    for file in sorted((a.root/'lib').glob('*.al')):
        units=[];stored=raw=compressed=sections=0
        for name,data in members(file.read_bytes()):
            if data[:8]!=b'ALDOAO\x02\x00':raise ValueError('incompatible member '+name)
            count=int.from_bytes(data[14:16],'little');size=536
            for i in range(count):
                p=24+32*i;codec=data[p+1];offset,n,r=struct.unpack_from('<QQQ',data,p+4)
                size+=r;compressed+=bool(codec);sections+=1
            stored+=len(data);raw+=size;units.append((len(data),name,data))
        if not units:continue
        _,name,data=max(units,key=lambda x:x[0]);sample=a.output/(file.stem+'-sample.ao');sample.write_bytes(data)
        p=subprocess.run([str(a.benchmark.resolve()),str(sample.resolve())],text=True,capture_output=True,check=True)
        measurement=json.loads(p.stdout)
        rows.append(dict(library=file.name,units=len(units),sections=sections,compressed_sections=compressed,stored_unit_bytes=stored,raw_unit_bytes=raw,stored_to_raw=stored/raw,sample=name,warm_cache_reader=measurement))
    (a.output/'sizes.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
