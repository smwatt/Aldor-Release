// Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
// Native/interpreted Word3 C/D crossings using real separately compiled bodies.
#include "axltop.h"
#include "archive.h"
#include "fint.h"
#include "foam_c.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
extern String compRootDir;
extern "C" int INIT__0_provider(void), INIT__0_dependent(void), INIT__0_client(void);
extern "C" FiWord DATATYPE_BRIDGE_DOMAIN;
extern "C" FiClos DATATYPE_BRIDGE_IDENTITY, DATATYPE_BRIDGE_WIDE, DATATYPE_BRIDGE_PROVIDER_INIT, DATATYPE_BRIDGE_DEPENDENT_INIT, DATATYPE_BRIDGE_CLIENT_INIT;
static FiClos original;
static bool armed;
static unsigned reentries;
static void rejected(char *reason,void *)
{ std::fprintf(stderr,"%s\n",reason);std::exit(2); }
extern "C" double *datatypeTestAlloc(unsigned long bytes,int census)
{ return fi0Alloc(bytes,census); }
// Test-only interposition, forwarding the actual allocator. A cold interpreter
// state snapshot allocates here and may reenter through a collector callback.
extern "C" MostAlignedType *datatypeTestInterpreterAlloc(unsigned code,ULong bytes)
{
        if(armed) {
                armed=false; ++reentries;
                fiThreadState.argBuffer[0]=DATATYPE_BRIDGE_DOMAIN;
                fiThreadState.argBuffer[1]=111; fiThreadState.argBuffer[2]=222;
                fiDataCall(original,3,0,0);
                fiStoForceGC();
        }
        return __stoAlloc(code,bytes);
}
int main(int argc,char **argv)
{
        if(argc!=2) return 1;
        osInit(); compRootDir=osGetEnv("ALDORROOT"); compInit();
        std::string ax=std::string(compRootDir)+"/lib/libaxllib.al";
        std::string fo=std::string(compRootDir)+"/lib/libfoam.al";
        arAddLibraryFile((char*)ax.c_str()); arAddLibraryFile((char*)fo.c_str());
        fiInitialiseFpu(); INIT__0_provider(); INIT__0_dependent(); INIT__0_client();
        for(FiClos c:{DATATYPE_BRIDGE_PROVIDER_INIT,DATATYPE_BRIDGE_DEPENDENT_INIT,DATATYPE_BRIDGE_CLIENT_INIT})
                ((void(*)(FiEnv))c->prog->fun)(c->env);
        original=DATATYPE_BRIDGE_IDENTITY;
        const bool cold=std::strcmp(argv[1],"cold")==0;
        const bool native=std::strcmp(argv[1],"native-caller")==0;
        const bool growth=std::strcmp(argv[1],"growth")==0;
        const bool shortPayload=std::strcmp(argv[1],"short-payload")==0;
        const bool wrongMode=std::strcmp(argv[1],"wrong-mode")==0;
        const bool wordMode=std::strcmp(argv[1],"word-mode")==0;
        const bool invalid=shortPayload||wrongMode||wordMode;
        fintBridgePrepare();
        fintFile(FileName::parse(cold||native||growth||invalid ? "dependent.ao" : "bridge.ao"));
        fintBridgeSetActive(1);
        const char *name=cold||native||invalid ? "identity" : growth ? "lastValue" : argv[1];
        FiClos closure=fintBridgeMakeClosure((char*)name);
        if(!closure) return 2;
        fiStoForceGC();
        // This embedding host has no Aldor main/exception bootstrap. Retain
        // the actual error reason through the established host callback.
        if(invalid) fiExceptionHandler=rejected;
        if(native) {
                // The generated native caller must use the interpreted entry
                // without guessing that an unrelated typed fcall is suitable.
                DATATYPE_BRIDGE_IDENTITY=closure;
                FiBits128 x={UINT64_C(81985529216486895),UINT64_C(18364758544493064720)};
                FiBits128 y=((FiBits128(*)(FiEnv,FiBits128))DATATYPE_BRIDGE_WIDE->prog->fun)(DATATYPE_BRIDGE_WIDE->env,x);
                if(y.lo!=x.lo || y.hi!=x.hi) return 3;
                DATATYPE_BRIDGE_IDENTITY=original;
        }
        else {
                if(wordMode) {fiDataCall(closure,0,DATATYPE_BRIDGE_DOMAIN,17);return 5;}
                int extent=growth ? 103 : shortPayload ? 2 : cold ? 3 : 4;
                fiMustTailPrepareExtraBuffer(extent);
                FiWord *buffer=fiDataBuffer(extent);
                buffer[0]=DATATYPE_BRIDGE_DOMAIN;
                if(growth) for(int i=0;i<51;++i) {buffer[1+2*i]=17;buffer[2+2*i]=19;}
                else {
                        int i=1;
                        if(!cold && !invalid) buffer[i++]=(FiWord)original;
                        buffer[i++]=17;buffer[i]=19;
                        if(wrongMode) buffer[3]=0;
                }
                if(cold) {
                        // Deliberately require a fresh state-save allocation.
                        fiThreadState.interpreterStateFreeList=NULL;
                        armed=true;
                }
                fiDataCall(closure,extent,0,0);
                if(invalid) return 5; // Invalid modes must have terminated.
                if(armed || reentries!=(cold ? 1U : 0U) ||
                   fiThreadState.argBuffer[0]!=17 || fiThreadState.argBuffer[1]!=19) return 4;
        }
        std::puts("DATATYPE-BRIDGE PASS");
        return 0;
}
