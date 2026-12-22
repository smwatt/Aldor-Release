#include "foamc_fint.hpp"
#include "foamc_adapter.h"
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <limits>
using FiBits128Sample=FiBits128;
static foamc_request request(foamc_operation op,unsigned w=64) {
    foamc_request r{}; r.op=op; r.width=w; return r;
}
int main() {
    using namespace aldor::foamc;
    static_assert(sizeof(foamc_bits128)==16);
    FiBits128Sample original{0x12345678abcdef01ULL,0x7fffffffffffffffULL};
    foamc_value args[4]{};
    args[0]=from_foam_bits(original);
    args[1]=to_value({0xf0f0f0f0f0f0f0f0ULL,0xf0f0f0f0f0f0f0f0ULL});
    foamc_result out{};
    auto r=request(FOAMC_OP_AND,128);
    assert(evaluate(r,args,2,out)==FOAMC_OK);
    assert(out.count==1);
    FiBits128Sample recovered{};
    to_foam_bits(recovered,out.values[0]);
    assert(recovered.lo==(original.lo&args[1].bits.lo));
    assert(recovered.hi==(original.hi&args[1].bits.hi));
    r=request(FOAMC_OP_ADD,64);r.signedness=FOAMC_SIGNED;r.mode=FOAMC_SATURATE;
    args[0]=to_value({0x7fffffffffffffffULL,0});args[1]=to_value({1,0});
    assert(evaluate(r,args,2,out)==FOAMC_OK);
    assert(out.values[0].bits.lo==0x7fffffffffffffffULL);
    r=request(FOAMC_OP_DIV,128);r.signedness=FOAMC_UNSIGNED;
    args[0]=to_value({1,3});args[1]=to_value({7,0});
    assert(evaluate(r,args,2,out)==FOAMC_OK && out.count==2);
    r=request(FOAMC_OP_INV_MOD);
    args[0]=to_value({3,0});args[1]=to_value({11,0});
    assert(evaluate(r,args,2,out)==FOAMC_OK);
    assert(out.values[0].bits.lo==4);
    r=request(FOAMC_OP_CHAR_NEXT,32);args[0]=to_value({0xd7ff,0});
    assert(evaluate(r,args,1,out)==FOAMC_OK);
    assert(out.values[0].bits.lo==0xe000);
    r=request(FOAMC_OP_CHAR_LT,32);
    args[0]=to_value({65,0});args[1]=to_value({66,0});
    assert(evaluate(r,args,2,out)==FOAMC_OK && out.values[0].bits.lo==1);
    r=request(FOAMC_OP_FMULADD,64);
    args[0].f64=1+std::ldexp(1.0,-27);
    args[1].f64=1-std::ldexp(1.0,-27);
    args[2].f64=-1;
    assert(evaluate(r,args,3,out)==FOAMC_OK);
    assert(out.values[0].f64==-std::ldexp(1.0,-54));
    r=request(FOAMC_OP_FISNAN,64);
    args[0].f64=std::numeric_limits<double>::quiet_NaN();
    assert(evaluate(r,args,1,out)==FOAMC_OK && out.values[0].bits.lo==1);
    r=request(FOAMC_OP_MUL,64);r.mode=FOAMC_CHECKED;
    args[0]=to_value({1,0});args[1]=to_value({1,0});
    assert(evaluate(r,args,2,out)==FOAMC_UNSUPPORTED);
    assert(foamc_i32_mul(UINT32_MAX,3,FOAMC_UNSIGNED,FOAMC_WRAP).value==UINT32_MAX-2);
    std::puts("PASS C++20 interpreter bridge / C99 direct ABI smoke");
}
