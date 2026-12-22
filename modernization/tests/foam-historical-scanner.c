/* Ordinary conservative references must keep their pre-Box behavior. */
#include "foam_c.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stddef.h>
#include <string.h>

extern void stoRegister(int code, CBool has_pointers);
extern unsigned stoCode(void *pointer);
#if defined(__clang__) || defined(__GNUC__)
#define NOINLINE __attribute__((noinline))
#else
#define NOINLINE
#endif
struct Node { struct Node *child; FiWord value; FiWord spare[6]; };
static struct Node *volatile global_root;
static unsigned checks;
#define CHECK(c) do { assert(c); ++checks; } while (0)
static NOINLINE struct Node *node(FiWord value)
{
        struct Node *p=(struct Node *)fi0Alloc(sizeof(*p),CENSUS_Rec);
        memset(p,0,sizeof(*p)); p->value=value; return p;
}
static NOINLINE void pressure(void)
{
        unsigned i;
        for(i=0;i<10000;i++) { struct Node *p=node(i);p->spare[0]=i^0x57; }
}
static NOINLINE void scrub(void)
{
        volatile uintptr_t words[8192];size_t i;
        for(i=0;i<sizeof(words)/sizeof(words[0]);i++)words[i]=0;
}
static NOINLINE void global_graph(void)
{
        struct Node *p=node(41);p->child=node(42);global_root=p;
}
static NOINLINE volatile FiWord *interior(void)
{
        FiWord *p=(FiWord *)fi0Alloc(128*sizeof(FiWord),CENSUS_Rec);
        p[2]=0x12345;p[13]=0x6789a;return p+11;
}
static NOINLINE FiWord *array_graph(void)
{
        FiWord *p=fiArrNew_Word(4);p[0]=(FiWord)(uintptr_t)node(87);p[1]=99;return p;
}
int main(void)
{
        unsigned i;struct Node *volatile saved;volatile FiWord *inside;
        FiWord *volatile array;FiWord *leaf;
        stoRootRegion((void *)&global_root,(char *)(void *)&global_root+sizeof(global_root));
        /* BoxArr's deferred managed identity must not allocate backing bytes
         * for historically empty native arrays. */
#define EMPTY_ARRAY(type) CHECK(fiArrNew_##type(0)==NULL)
        EMPTY_ARRAY(Char);EMPTY_ARRAY(Bool);EMPTY_ARRAY(Byte);EMPTY_ARRAY(HInt);
        EMPTY_ARRAY(SInt);EMPTY_ARRAY(SFlo);EMPTY_ARRAY(DFlo);EMPTY_ARRAY(Word);
        EMPTY_ARRAY(Ptr);EMPTY_ARRAY(Nil);EMPTY_ARRAY(Rec);EMPTY_ARRAY(Arr);
        EMPTY_ARRAY(Arb);EMPTY_ARRAY(RRec);EMPTY_ARRAY(TR);EMPTY_ARRAY(BInt);
        EMPTY_ARRAY(Clos);
#undef EMPTY_ARRAY
        fiInitialiseFpu();global_graph();scrub();pressure();fiStoForceGC();
        CHECK(global_root->value==41);CHECK(global_root->child->value==42);
        global_root->child->value=43;fiStoForceGC();CHECK(global_root->child->value==43);
        saved=global_root;global_root=NULL;scrub();pressure();fiStoForceGC();
        CHECK(saved->value==41);CHECK(saved->child->value==43);
        inside=interior();scrub();pressure();fiStoForceGC();
        CHECK(inside[-9]==0x12345);CHECK(inside[2]==0x6789a);
        inside[2]=91;pressure();fiStoForceGC();CHECK(inside[2]==91);
        array=array_graph();scrub();pressure();fiStoForceGC();
        CHECK(array[1]==99);CHECK(((struct Node *)(uintptr_t)array[0])->value==87);
        ((struct Node *)(uintptr_t)array[0])->value=88;fiStoForceGC();
        CHECK(((struct Node *)(uintptr_t)array[0])->value==88);
        /* Raw-record offsets and trailing-array addressing remain ordinary
         * pointer-bearing allocations. Check aliases as well as retention. */
        {
                FiSInt offsets[4]={0,sizeof(FiWord),2*sizeof(FiWord),3*sizeof(FiWord)};
                FiRRec volatile raw=fiRawRecordNew(3,offsets);
                FiWord *a=(FiWord *)(uintptr_t)fiRawRecordElt(raw,0,offsets);
                FiWord *b=(FiWord *)(uintptr_t)fiRawRecordElt(raw,1,offsets);
                FiWord *c=(FiWord *)(uintptr_t)fiRawRecordElt(raw,2,offsets);
                *a=(FiWord)(uintptr_t)node(177);*b=178;*c=179;
                scrub();pressure();fiStoForceGC();
                CHECK((char *)b-(char *)a==(ptrdiff_t)sizeof(FiWord));
                CHECK(((struct Node *)(uintptr_t)*a)->value==177);
                CHECK(*b==178);CHECK(*c==179);*b=180;
                CHECK(*(FiWord *)(uintptr_t)fiRawRecordElt(raw,1,offsets)==180);
        }
        {
                struct Trailing {struct Node *owner;FiDFlo scale;FiWord data[fiNARY];};
                struct Trailing *volatile t=fiNARYNew(struct Trailing,FiWord,9);
                t->owner=node(211);t->scale=1.25;
                for(i=0;i<9;i++)t->data[i]=300+i;
                scrub();pressure();fiStoForceGC();
                CHECK(t->owner->value==211);CHECK(t->scale==1.25);
                CHECK(offsetof(struct Trailing,data)==sizeof(struct Node *)+sizeof(FiDFlo));
                for(i=0;i<9;i++)CHECK(t->data[i]==300+i);
                t->owner->value=212;fiStoForceGC();CHECK(t->owner->value==212);
        }
        stoRegister(30,0);leaf=(FiWord *)fi0Alloc(16,CENSUS_Rec);stoRecode(leaf,30);
        leaf[0]=0xdeadbeef;leaf[1]=(FiWord)(uintptr_t)saved;
        pressure();fiStoForceGC();CHECK(stoCode(leaf)==30);CHECK(leaf[0]==0xdeadbeef);
        for(i=0;i<16;i++){pressure();fiStoForceGC();CHECK(saved->child->value==43);CHECK(inside[2]==91);}
        {struct Node *p=node(123);CHECK(p->value==123);fiFree((FiPtr)p);}
        printf("ORDINARY SCANNER PASS %u\n",checks);return 0;
}
