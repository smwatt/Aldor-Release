// Exercise condition rendering independently of FOAM optimization.
#include "axltop.h"
#include "ccode.h"
#include <cstdio>
#include <cstdlib>
#include <string>
static std::string render(CCode c) {
    FILE *f=tmpfile(); if(!f)std::exit(2);
    ccoPrint(f,c,CCOM_StandardC);rewind(f);std::string s;int ch;
    while((ch=fgetc(f))!=EOF)s+=char(ch);
    fclose(f);ccoFree(c);return s;
}
int main(int argc,char **argv) {
    if(argc!=2)return 2;
    osInit();dbInit();sxiInit();
    FILE *out=fopen(argv[1],"w");if(!out)return 2;
    fputs("int main(void) {long a=1,b=1,c=0; long v[2]={1,0}; double x=1,y=2,z=3;\n",out);
    unsigned count=0;
    auto check=[&](CCode tree,const char *expected,bool emit=true) {
        auto s=render(tree);
        if(s.find(expected)==std::string::npos){fprintf(stderr,"Expected %s; got %s\n",expected,s.c_str());exit(1);}
        if(emit)fputs(s.c_str(),out);
        ++count;
    };
    auto eq=[](){return ccoEQ(ccoIdOf("a"),ccoIdOf("b"));};
    auto body=[](){return ccoStat(ccoAsst(ccoIdOf("c"),ccoIntOf(1)));};
    check(ccoIf(eq(),body(),CCode{}),"if (a == b)");
    check(ccoIf(ccoParen(ccoParen(eq())),body(),CCode{}),"if (a == b)");
    check(ccoIf(ccoParen(ccoEQ(ccoParen(eq()),ccoIntOf(1))),body(),CCode{}),"if ((a == b) == 1L)");
    check(ccoIf(ccoParen(ccoEQ(ccoCast(ccoLong(),ccoIdOf("a")),ccoARef(ccoIdOf("v"),ccoIntOf(0)))),body(),CCode{}),"if ((long ) a == v[0L])");
    check(ccoIf(ccoParen(ccoEQ(ccoParen(ccoPlus(ccoIdOf("x"),ccoIdOf("y"))),ccoIdOf("z"))),body(),CCode{}),"if ((x + y) == z)");
    check(ccoIf(ccoParen(ccoAsst(ccoIdOf("c"),ccoIntOf(1))),body(),CCode{}),"if ((c = 1L))");
    check(ccoWhile(ccoParen(eq()),ccoBreak()),"while (a == b)");
    check(ccoDo(body(),ccoParen(ccoEQ(ccoIdOf("a"),ccoIntOf(0)))),"while (a == 0L)");
    check(ccoFor(CCode{},ccoParen(eq()),CCode{},ccoBreak()),"for (; a == b; )");
    check(ccoSwitch(ccoParen(eq()),ccoCompound(ccoMany1(ccoBreak()))),"switch (a == b)",false);
    check(ccoParen(eq()),"(a == b)",false);
    check(ccoParen(ccoPlus(ccoIdOf("x"),ccoParen(ccoPlus(ccoIdOf("y"),ccoIdOf("z"))))),"(x + (y + z))",false);
    fputs("return c != 1;}\n",out);fclose(out);
    printf("CONDITIONS %u\n",count);return 0;
}
