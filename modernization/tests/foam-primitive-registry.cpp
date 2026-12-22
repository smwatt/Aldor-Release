// Machine-readable live registry, not a second list of operation assignments.
#include "axltop.h"
#include "foamop.h"
#include <cstdio>
#include <cstring>
static const char *support(FoamOpSupport s) {
    switch(s) {case FoamOpSupport::Unknown:return "unknown";
    case FoamOpSupport::Unsupported:return "unsupported";
    case FoamOpSupport::Implemented:return "implemented";
    case FoamOpSupport::Approximate:return "approximate";}
    return "unknown";
}
int main(int argc, char **argv) {
    osInit();dbInit();sxiInit();foamInit();
    // Compiler metadata only: these are separate namespaces, not BCall IDs.
    if (argc == 2 && !std::strcmp(argv[1], "--structure")) {
        for (int tag=0;tag<FOAM_TAG_LIMIT;++tag) {
            if (tag == FOAM_LIMIT) continue; // Frozen bound, not an instruction.
            auto &info=foamInfo(tag);
            std::printf("{\"namespace\":\"tag\",\"identity\":%d,\"name\":\"%s\","
                        "\"arity\":%d,\"operand_encoding\":\"%s\",\"wire_tag\":%d}\n",
                        tag,info.str,info.argc,info.argf,foamWireTag(tag,0));
        }
        for (unsigned code=0;code<=UINT16_MAX;++code) {
            FoamScalarInfo info{};
            if (!foamScalarInfo({std::uint16_t(code)},info)) continue;
            std::printf("{\"namespace\":\"scalar-type\",\"identity\":%u,"
                        "\"name\":\"%s\",\"width\":%u,\"carrier\":\"%s\"}\n",
                        code,info.name.c_str(),info.width,foamStr(info.carrier));
        }
        return 0;
    }
    if (argc != 1) return 2;
    for(unsigned n=0;n<65536;++n) {
        FoamOpInfo i{};if(!foamOpInfo(n,i))continue;
        std::printf("{\"namespace\":\"%s\",\"selector\":%u,\"name\":\"%s\",\"family\":%u,\"width\":%u,\"mode\":%u,\"mathematical_selector\":%u,\"annotation_count\":%u,\"arguments\":[",
                    i.legacy?"legacy":"scalar",n,i.name(),foamOpFamily(i.selector),i.legacy?0:1u<<foamOpWidth(i.selector),i.legacy?0:foamOpMode(i.selector),foamChainBase(n),foamChainAnnotations(i));
        for(unsigned a=0;a<i.argumentCount();++a) {
            auto s=i.argument(a);FoamScalarInfo t{};foamScalarInfo(s.scalar,t);
            std::printf("%s{\"carrier\":\"%s\",\"interpretation\":\"%s\",\"width\":%u,\"immediate\":%s}",a?",":"",foamStr(s.type),t.name.c_str(),t.width,s.immediate?"true":"false");
        }
        std::printf("],\"results\":[");
        for(unsigned a=0;a<i.resultCount();++a) {
            auto s=i.result(a);FoamScalarInfo t{};foamScalarInfo(s.scalar,t);
            std::printf("%s{\"carrier\":\"%s\",\"interpretation\":\"%s\",\"width\":%u}",a?",":"",foamStr(s.type),t.name.c_str(),t.width);
        }
        std::printf("],\"backends\":{\"interpreter\":\"%s\",\"C99\":\"%s\",\"SBCL\":\"%s\",\"Guile\":\"%s\"}}\n",support(i.support(FoamOpBackend::Interpreter)),support(i.support(FoamOpBackend::C99)),support(i.support(FoamOpBackend::CommonLisp)),support(i.support(FoamOpBackend::Scheme)));
    }
}
