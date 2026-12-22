#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <inttypes.h>
#include <string.h>
#include "math-client.c"
extern int INIT__0_rtexns(void);extern FiClos G_UGN5B_rtexns;
#define W(x) ((FiWord)(uintptr_t)(x))
static void one(unsigned op,unsigned nat,FiWord x,FiWord y,FiWord z,uint64_t index){
 FiWord a,b,c;mRun(W(op),W(nat),x,y,z,W(index),&a,&b,&c);
 printf("%s|%s|%s|%" PRId64 "\n",(char*)mFormat(a),(char*)mFormat(b),(char*)mFormat(c),(int64_t)mHash(x));
}
int main(void){
 setvbuf(stdout,NULL,_IOLBF,0);fiInitialiseFpu();INIT__0_rtexns();fiCall0(void,G_UGN5B_rtexns);TASK_INIT();TASK_INITIALIZE;
 char *line=0;size_t cap=0;unsigned count=0;if(getline(&line,&cap,stdin)<0)return 3;count=strtoul(line,0,10);
 for(unsigned i=0;i<count;++i){
  if(getline(&line,&cap,stdin)<0)return 4;char *save=0,*tok=strtok_r(line,"|\n",&save);unsigned op=strtoul(tok,0,10);unsigned nat=strtoul(strtok_r(0,"|\n",&save),0,10);
  FiWord x=mParse((FiWord)strtok_r(0,"|\n",&save)),y=mParse((FiWord)strtok_r(0,"|\n",&save)),z=mParse((FiWord)strtok_r(0,"|\n",&save));uint64_t index=strtoull(strtok_r(0,"|\n",&save),0,10);
  FiBool ok;FiWord exception;fiVoidBlock(ok,exception,one(op,nat,x,y,z,index));if(!ok){free(line);return 0;}
  if(i%41==0)fiStoForceGC();
 }
 free(line);return 0;
}
