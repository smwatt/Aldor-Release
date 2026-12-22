// Measure the real section reader against raw version 29 storage.
#include "aoformat.h"
#include <chrono>
#include <cstdlib>
int main(int argc,char **argv) {
    if(argc!=2) return 2;
    FILE *input=fopen(argv[1],"rb"), *raw=tmpfile(); if(!input || !raw) return 2;
    if(fseek(input,0,SEEK_END)) return 2;
    auto size=ftell(input); ao29::Directory directory,plain;
    if(size<8 || !ao29::readDirectory(input,8,size-8,directory)) return 2;
    std::uint64_t next=ao29::headerSize;
    for(const auto &s:directory.sections) {
        std::vector<unsigned char> data;
        if(!ao29::readSection(input,8,s,data)) return 2;
        auto entry=s; entry.offset=next; entry.codec=0; entry.storedSize=entry.rawSize;
        if(!ao29::seek(raw,0,next) || fwrite(data.data(),1,data.size(),raw)!=data.size()) return 2;
        next+=data.size(); plain.sections.push_back(entry);
    }
    if(!ao29::writeDirectory(raw,0,plain)) return 2;
    auto measure=[](FILE *f,unsigned base,const ao29::Directory &d,bool symbols) {
        auto start=std::chrono::steady_clock::now();
        for(unsigned i=0;i<100;++i) for(const auto &s:d.sections) {
            if(symbols && s.name!=0) continue;
            std::vector<unsigned char> data; if(!ao29::readSection(f,base,s,data)) std::exit(2);
        }
        return std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-start).count()/100;
    };
    auto compressedAll=measure(input,8,directory,false),rawAll=measure(raw,0,plain,false);
    auto compressedSymbols=measure(input,8,directory,true),rawSymbols=measure(raw,0,plain,true);
    printf("{\"stored_bytes\":%ld,\"raw_bytes\":%llu,\"all_stored_us\":%.3f,\"all_raw_us\":%.3f,\"syme_stored_us\":%.3f,\"syme_raw_us\":%.3f}\n",
           size,static_cast<unsigned long long>(next+8),compressedAll,rawAll,compressedSymbols,rawSymbols);
    fclose(input); fclose(raw);
}
