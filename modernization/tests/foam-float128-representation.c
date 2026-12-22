/* Strict C99 checks for the portable binary128 carrier and comparisons. */
#include "foamc_float128.h"
#include <stdio.h>
#include <string.h>
static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"failed: %s\n",#x); return 1; } } while (0)
int main(void) {
    foamc_float128 x;
    typedef char carrier_is_16_bytes[(sizeof(foamc_float128)==16)?1:-1];
    (void)sizeof(carrier_is_16_bytes);
    x=foamc_f128_zero(); CHECK(x.lo==0 && x.hi==0 && foamc_f128_classify(x)==FOAMC_F128_ZERO);
    x=foamc_f128_neg_zero(); CHECK(x.lo==0 && x.hi==UINT64_C(0x8000000000000000)); CHECK(foamc_f128_sign(x)==1 && foamc_f128_is_zero(x));
    x=foamc_f128_one(); CHECK(x.lo==0 && x.hi==UINT64_C(0x3fff000000000000));
    x=foamc_f128_neg_one(); CHECK(x.hi==UINT64_C(0xbfff000000000000) && foamc_f128_sign(x)==1);
    x=foamc_f128_min_val(); CHECK(x.lo==UINT64_MAX && x.hi==UINT64_C(0xfffeffffffffffff));
    x=foamc_f128_max_val(); CHECK(x.lo==UINT64_MAX && x.hi==UINT64_C(0x7ffeffffffffffff));
    x=foamc_f128_eps(); CHECK(x.lo==0 && x.hi==UINT64_C(0x3f8f000000000000));
    x=foamc_f128_min_norm(); CHECK(x.lo==0 && x.hi==UINT64_C(0x0001000000000000) && foamc_f128_is_normal(x));
    x=foamc_f128_min_sub(); CHECK(x.lo==1 && x.hi==0 && foamc_f128_is_subnormal(x));
    x=foamc_f128_bits(UINT64_MAX,UINT64_C(0x0000ffffffffffff)); CHECK(foamc_f128_is_subnormal(x));
    x=foamc_f128_pos_inf(); CHECK(foamc_f128_classify(x)==FOAMC_F128_INFINITY && foamc_f128_is_inf(x));
    x=foamc_f128_neg_inf(); CHECK(foamc_f128_sign(x)==1 && foamc_f128_is_inf(x));
    x=foamc_f128_qnan(); CHECK(x.lo==0 && x.hi==UINT64_C(0x7fff800000000000) && foamc_f128_classify(x)==FOAMC_F128_QNAN);
    x=foamc_f128_bits(1,UINT64_C(0x7fff000000000000)); CHECK(foamc_f128_classify(x)==FOAMC_F128_SNAN && foamc_f128_is_nan(x));
    x=foamc_f128_bits(UINT64_C(0x0123456789abcdef),UINT64_C(0xfedcba9876543210));
    { unsigned char bytes[16]; foamc_float128 y; memcpy(bytes,&x,16); memcpy(&y,bytes,16); CHECK(y.lo==x.lo && y.hi==x.hi); }
    CHECK(foamc_f128_exponent(foamc_f128_min_norm())==1);
    CHECK(foamc_f128_exponent(foamc_f128_one())==16383);
    CHECK(foamc_f128_fraction_high(foamc_f128_max_val())==FOAMC_F128_FRAC_HI);
    CHECK(foamc_f128_is_finite(foamc_f128_max_val()));
    CHECK(!foamc_f128_is_finite(foamc_f128_pos_inf()));
    CHECK(foamc_f128_cmp(foamc_f128_neg_one(),foamc_f128_zero())==-1);
    CHECK(foamc_f128_cmp(foamc_f128_one(),foamc_f128_neg_one())==1);
    CHECK(foamc_f128_cmp(foamc_f128_neg_zero(),foamc_f128_zero())==0);
    CHECK(foamc_f128_eq(foamc_f128_neg_zero(),foamc_f128_zero()));
    CHECK(foamc_f128_lt(foamc_f128_neg_inf(),foamc_f128_bits(UINT64_MAX,UINT64_C(0xfffeffffffffffff))));
    CHECK(foamc_f128_gt(foamc_f128_pos_inf(),foamc_f128_max_val()));
    CHECK(foamc_f128_gt(foamc_f128_min_sub(),foamc_f128_zero()));
    CHECK(foamc_f128_lt(foamc_f128_bits(1,UINT64_C(0x8000000000000000)),foamc_f128_neg_zero()));
    CHECK(foamc_f128_cmp(foamc_f128_qnan(),foamc_f128_one())==0);
    CHECK(!foamc_f128_eq(foamc_f128_qnan(),foamc_f128_qnan()));
    CHECK(foamc_f128_ne(foamc_f128_qnan(),foamc_f128_qnan()));
    CHECK(!foamc_f128_lt(foamc_f128_qnan(),foamc_f128_one()));
    CHECK(!foamc_f128_le(foamc_f128_qnan(),foamc_f128_one()));
    CHECK(!foamc_f128_gt(foamc_f128_qnan(),foamc_f128_one()));
    CHECK(!foamc_f128_ge(foamc_f128_qnan(),foamc_f128_one()));
    CHECK(foamc_f128_is_zero(foamc_f128_zero()));
    CHECK(foamc_f128_is_zero(foamc_f128_neg_zero()));
    CHECK(foamc_f128_is_negative(foamc_f128_neg_one()));
    CHECK(foamc_f128_is_negative(foamc_f128_neg_inf()));
    CHECK(!foamc_f128_is_negative(foamc_f128_neg_zero()));
    CHECK(!foamc_f128_is_negative(foamc_f128_qnan()));
    CHECK(foamc_f128_is_positive(foamc_f128_one()));
    CHECK(foamc_f128_is_positive(foamc_f128_pos_inf()));
    CHECK(!foamc_f128_is_positive(foamc_f128_zero()));
    CHECK(foamc_f128_is_finite(foamc_f128_min_sub()));
    CHECK(foamc_f128_is_finite(foamc_f128_max_val()));
    CHECK(!foamc_f128_is_finite(foamc_f128_pos_inf()));
    CHECK(!foamc_f128_is_finite(foamc_f128_qnan()));
    CHECK(foamc_f128_is_inf(foamc_f128_pos_inf()));
    CHECK(foamc_f128_is_inf(foamc_f128_neg_inf()));
    CHECK(!foamc_f128_is_inf(foamc_f128_max_val()));
    CHECK(foamc_f128_is_nan(foamc_f128_qnan()));
    CHECK(foamc_f128_is_nan(foamc_f128_bits(1,UINT64_C(0x7fff000000000000))));
    CHECK(!foamc_f128_is_nan(foamc_f128_max_val()));
    CHECK(foamc_f128_sign(foamc_f128_neg_zero()));
    CHECK(foamc_f128_sign(foamc_f128_bits(1,UINT64_C(0xffff000000000000))));
    CHECK(!foamc_f128_sign(foamc_f128_pos_inf()));
    { foamc_float128 samples[]={foamc_f128_zero(),foamc_f128_neg_zero(),foamc_f128_one(),foamc_f128_neg_one(),
        foamc_f128_min_sub(),foamc_f128_bits(1,FOAMC_F128_SIGN),foamc_f128_max_val(),foamc_f128_min_val(),
        foamc_f128_pos_inf(),foamc_f128_neg_inf(),foamc_f128_qnan(),foamc_f128_bits(1,UINT64_C(0xffff000000000000))};
      unsigned i; for(i=0;i<12;i++) {
        foamc_float128 neg=foamc_f128_neg(samples[i]),abs=foamc_f128_abs(samples[i]);
        CHECK(neg.lo==samples[i].lo && neg.hi==(samples[i].hi^FOAMC_F128_SIGN));
        CHECK(abs.lo==samples[i].lo && abs.hi==(samples[i].hi&~FOAMC_F128_SIGN));
      }
    }
    { foamc_float128 x;
      x=foamc_f128_next(foamc_f128_zero()); CHECK(x.lo==1 && x.hi==0);
      x=foamc_f128_next(foamc_f128_neg_zero()); CHECK(x.lo==1 && x.hi==0);
      x=foamc_f128_prev(foamc_f128_zero()); CHECK(x.lo==1 && x.hi==FOAMC_F128_SIGN);
      x=foamc_f128_prev(foamc_f128_neg_zero()); CHECK(x.lo==1 && x.hi==FOAMC_F128_SIGN);
      x=foamc_f128_next(foamc_f128_pos_inf()); CHECK(x.lo==0 && x.hi==UINT64_C(0x7fff000000000000));
      x=foamc_f128_prev(foamc_f128_neg_inf()); CHECK(x.lo==0 && x.hi==UINT64_C(0xffff000000000000));
      x=foamc_f128_next(foamc_f128_min_val()); CHECK(x.lo==UINT64_MAX-1 && x.hi==UINT64_C(0xfffeffffffffffff));
      x=foamc_f128_prev(foamc_f128_min_val()); CHECK(foamc_f128_is_inf(x) && foamc_f128_sign(x));
      x=foamc_f128_next(foamc_f128_max_val()); CHECK(foamc_f128_is_inf(x) && !foamc_f128_sign(x));
      x=foamc_f128_prev(foamc_f128_max_val()); CHECK(x.lo==UINT64_MAX-1 && x.hi==UINT64_C(0x7ffeffffffffffff));
      x=foamc_f128_next(foamc_f128_bits(9,UINT64_C(0xffff800000000123)));
      CHECK(x.lo==9 && x.hi==UINT64_C(0xffff800000000123));
      x=foamc_f128_prev(foamc_f128_bits(9,UINT64_C(0x7fff000000000123)));
      CHECK(x.lo==9 && x.hi==UINT64_C(0x7fff000000000123));
    }
    printf("%u\n",checks); return 0;
}
