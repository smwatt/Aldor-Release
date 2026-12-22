// Version 29 section transport acceptance; no compiler initialization required.
#include "aoformat.h"
#include <cassert>
#include <cstdio>
#include <vector>
#include <random>
int main() {
    using namespace ao29;
    unsigned checks=0;
    auto check=[&](bool b){if(!b) std::abort(); ++checks;};
    for(unsigned name=0;name<16;++name) for(bool compress: {false,true}) {
        std::vector<unsigned char> raw(8192,static_cast<unsigned char>(name));
        auto encoded=encode(raw.data(),raw.size(),compress);
        check(encoded.entry.codec==unsigned(compress));
        FILE *f=tmpfile(); check(f!=nullptr);
        Directory d; encoded.entry.name=name; encoded.entry.offset=headerSize;
        d.sections.push_back(encoded.entry);
        check(writeDirectory(f,0,d));
        check(fseek(f,headerSize,SEEK_SET)==0);
        check(fwrite(encoded.bytes.data(),1,encoded.bytes.size(),f)==encoded.bytes.size());
        Directory loaded; check(readDirectory(f,0,headerSize+encoded.bytes.size(),loaded));
        std::vector<unsigned char> decoded;
        check(readSection(f,0,loaded.sections[0],decoded)); check(decoded==raw);
        auto encoded2=encode(raw.data(),raw.size(),compress);
        check(encoded.bytes==encoded2.bytes);
        // Integrity, offset, length and truncation rejection.
        auto bad=loaded.sections[0]; bad.checksum^=1;
        check(!readSection(f,0,bad,decoded));
        check(!readDirectory(f,0,headerSize+encoded.bytes.size()-1,loaded));
        d.sections[0].rawSize=maximumSectionSize+1; check(writeDirectory(f,0,d));
        check(!readDirectory(f,0,headerSize+encoded.bytes.size(),loaded));
        fclose(f);
    }
    // Empty and incompressible input choose raw storage.
    check(encode(nullptr,0).entry.codec==0);
    std::mt19937 random(42); std::vector<unsigned char> noise(4096);
    for(auto &b:noise) b=random();
    auto raw=encode(noise.data(),noise.size()); check(raw.entry.codec==0);
    // Two sections at a nonzero archive-member base. Selective loading must
    // not inspect the intentionally corrupt first section.
    FILE *f=tmpfile(); check(f!=nullptr); constexpr unsigned base=114;
    std::vector<unsigned char> data(131072,42);
    auto a=encode(data.data(),data.size()), b=encode(data.data(),data.size());
    a.entry.name=0; a.entry.offset=headerSize;
    b.entry.name=1; b.entry.offset=headerSize+a.bytes.size();
    Directory d; d.sections={a.entry,b.entry}; check(writeDirectory(f,base,d));
    check(seek(f,base,a.entry.offset)); a.bytes[0]^=1;
    check(fwrite(a.bytes.data(),1,a.bytes.size(),f)==a.bytes.size());
    check(fwrite(b.bytes.data(),1,b.bytes.size(),f)==b.bytes.size());
    auto size=headerSize+a.bytes.size()+b.bytes.size();
    Directory loaded; check(readDirectory(f,base,size,loaded));
    std::vector<unsigned char> decoded;
    check(readSection(f,base,loaded.sections[1],decoded)); check(decoded==data);
    check(!readSection(f,base,loaded.sections[0],decoded));
    // A member cannot borrow bytes from a following archive member.
    check(!readDirectory(f,base,size-1,loaded));
    for(unsigned mutation=0;mutation<10;++mutation) {
        auto bad=d;
        switch(mutation) {
        case 0:bad.sections[1].name=0;break;
        case 1:bad.sections[0].name=16;break;
        case 2:bad.sections[0].codec=2;break;
        case 3:bad.sections[1].offset++;break;
        case 4:bad.sections[0].offset=UINT64_MAX;break;
        case 5:bad.sections[0].storedSize=UINT64_MAX;break;
        case 6:bad.sections[0].rawSize=UINT64_MAX;break;
        case 7:bad.sections[0].codec=0;break;
        case 8:bad.sections[0].rawSize=0;break;
        case 9:bad.sections[0].storedSize=0;break;
        }
        check(writeDirectory(f,base,bad)); check(!readDirectory(f,base,size,loaded));
    }
    // Valid directory but malformed streams: truncation, trailing data,
    // too-small/too-large decoded declaration and checksum mismatch.
    auto entry=b.entry;
    for(unsigned mutation=0;mutation<5;++mutation) {
        auto bad=entry;
        switch(mutation) {
        case 0:--bad.storedSize;break;
        case 1:++bad.storedSize;break;
        case 2:--bad.rawSize;break;
        case 3:++bad.rawSize;break;
        case 4:bad.checksum^=1;break;
        }
        check(!readSection(f,base,bad,decoded)); check(decoded.empty());
    }
    // Reject every incompatible header discriminator and reserved byte.
    for(unsigned offset: {0u,2u,4u,6u,8u,12u,18u,80u}) {
        check(writeDirectory(f,base,d));
        check(seek(f,base,offset)); unsigned char byte=255;
        check(fwrite(&byte,1,1,f)==1); check(!readDirectory(f,base,size,loaded));
    }
    fclose(f);
    // Optional AO29.7 representation provenance occupies the previously zero
    // header word. Transport preserves its opaque ID; compiler semantics reject
    // an unknown ID. Earlier minors must keep the reserved word zero.
    f=tmpfile(); check(f!=nullptr);
    for (unsigned profile: {0u,1u,2u,3u,0xffffffffu}) {
        Directory required; required.minor=7; required.boxProfile=profile;
        check(writeDirectory(f,0,required));
        Directory observed;
        check(readDirectory(f,0,headerSize,observed));
        check(observed.minor==7 && observed.boxProfile==profile);
    }
    for (unsigned minor=0;minor<7;++minor) {
        Directory required; required.minor=minor; required.boxProfile=1;
        check(!writeDirectory(f,0,required));
    }
    fclose(f);
    // RFC 1950/1951 fixture: first 32768 encoded bytes produce exactly
    // 32768 decoded bytes in a non-final block, requiring another input chunk.
    // Z_BUF_ERROR on an empty-input drain is not corruption in this state.
    std::vector<unsigned char> stream{0x78,0x01};
    auto appendHex=[&](const char *hex) {
        auto digit=[](char c){return c>='a' ? c-'a'+10 : c-'0';};
        for(unsigned i=0;hex[i];i+=2)stream.push_back((digit(hex[i])<<4)|digit(hex[i+1]));
    };
    appendHex("7274440300000000ffff"); // 17 A bytes, then Z_SYNC_FLUSH.
    constexpr unsigned middle=32751;
    stream.push_back(0); // Non-final stored DEFLATE block, byte aligned.
    for(unsigned value:{middle,65535-middle}) {stream.push_back(value&255);stream.push_back(value>>8);}
    stream.insert(stream.end(),middle,0);
    appendHex("73741c05a360148c8251300a46c1281805a360148c8251300a46c1281805a360148c8251300a46c1281805a360148c8251300a46c1281805a360148c8251300a863e0000");
    std::vector<unsigned char> expected(17,'A');expected.insert(expected.end(),middle,0);expected.insert(expected.end(),10000,'A');
    auto adler=adler32(adler32(0,Z_NULL,0),expected.data(),expected.size());
    for(int shift=24;shift>=0;shift-=8)stream.push_back((adler>>shift)&255);
    std::vector<unsigned char> control(expected.size());uLongf controlSize=control.size();
    check(uncompress(control.data(),&controlSize,stream.data(),stream.size())==Z_OK && control==expected);
    f=tmpfile();check(f!=nullptr);check(fwrite(stream.data(),1,stream.size(),f)==stream.size());
    Section boundary{0,1,0,stream.size(),expected.size(),std::uint32_t(crc32(0,expected.data(),expected.size()))};
    check(readSection(f,0,boundary,decoded));check(decoded==expected);fclose(f);
    printf("%u\n",checks);
}
