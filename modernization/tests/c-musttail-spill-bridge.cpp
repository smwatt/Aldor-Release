// Copyright (C) 2026 Stephen M. Watt.
// See legal/LICENSE in the Aldor distribution for licensing terms.
// Cold-capacity compatibility bridge: all 201 returned words must be captured.
#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include <cstdio>
#include <cstdlib>
#include <string>
extern String compRootDir;
int main(int argc,char **argv) {
 if(argc!=2)return 64;
 osInit();compRootDir=osGetEnv("ALDORROOT");compInit();
 std::string root=compRootDir;
 arAddLibraryFile(strCopy((root+"/lib/libaxllib.al").c_str()));
 fintBridgePrepare();fintFile(FileName::parse(argv[1]));
 FiClos c=fintBridgeMakeClosure((char*)"producer");
 if(!c||!c->prog->fcall)return 2;
 fintBridgeSetActive(1);
 std::free(fiThreadState.exceptionalBuffer);
 fiThreadState.exceptionalBuffer=nullptr;fiThreadState.exceptionalCapacity=0;
 using Entry=FiWord(*)(FiEnv,FiWord,FiWord,FiWord);
 std::fprintf(stderr,"before bridge: capacity=%lu pointer=%p results=201\n",fiThreadState.exceptionalCapacity,(void*)fiThreadState.exceptionalBuffer);
 FiWord first=((Entry)c->prog->fcall)(c->env,0,0,0);
 if(first!=1||fiThreadState.exceptionalCapacity<200)return 3;
 for(int i=1;i<201;++i)if(fiThreadState.exceptionalBuffer[i-1]!=(FiWord)i+1)return 4;
 std::puts("201 bridge results captured correctly");
}