//
// Fast Finite Field Transform.
//
// Stephen M. Watt 2023-11-20 to 2023-11-22.


#include <stdexcept>
#include <type_traits>
#include <initializer_list>
#include <cstdlib>
#include <climits>
#include <cinttypes>
#include <cstdint>
#include <limits>


///////////////////////////////////////////////////////////////////////////////
///
/// Misc utilities.
///
template <typename T> T min2(T a, T b) { return a < b ? a : b; }

// Reverse of j considered as integer of nb bits.
template <typename uint_t>
uint_t bitReverse(uint_t j, size_t nb) {
        uint_t r = 0;
        for ( ; nb--; j >>= 1) r = (r << 1) | (j & 1);
        return r;
}

template <typename uint_t>
bool is2pow(uint_t n) {
    bool seen1 = false;
    for ( ; n ; n >>= 1) if (n & 1) { if (seen1) return false; seen1 = true; }
    return seen1;
}

// floor(log[2](n))   1->0, 2..3->1, 4..7->2, etc.
template <typename uint_t>
constexpr unsigned floorLg(uint_t n) {
    unsigned r = 0;
    while (n >>= 1) ++r;
    return r;
}

// ceil(log[2](n))   1->0, 2->1, 3..4->2, 5..8->3, etc.
template <typename uint_t>
constexpr unsigned ceilLg(uint_t n) {
    return n <= 1 ? 0 : floorLg(uint_t(n - 1)) + 1;
}



///////////////////////////////////////////////////////////////////////////////
///
/// Integer types capable of holding all products without overflow.
///
template <typename T> struct uprod_t { using type = __uint128_t; };
template <typename T> struct sprod_t { using type = __int128_t;  };

template <> struct uprod_t<uint8_t>  { using type = uint16_t; };
template <> struct uprod_t<uint16_t> { using type = uint32_t; };
template <> struct uprod_t<uint32_t> { using type = uint64_t; };

template <> struct sprod_t<uint8_t>  { using type = int16_t; };
template <> struct sprod_t<uint16_t> { using type = int32_t; };
template <> struct sprod_t<uint32_t> { using type = int64_t; };


///////////////////////////////////////////////////////////////////////////////
///
/// Integers mod M.  
///
/// The modulus must fit in rep_t, which should be an unsigned type.
///

template <typename _rep_t, _rep_t _modulus>
class zmod_t {

    using ubig_t = typename uprod_t<_rep_t>::type;
    using sbig_t = typename sprod_t<_rep_t>::type;

    _rep_t val;    // Hide rep in case we later use Montgomery multiplication.


public:
    using rep_t = _rep_t;
    static constexpr rep_t modulus = _modulus;

    static constexpr zmod_t newUnchecked(rep_t v) {
        zmod_t r;
        r.val = v;
        return r;
    }

    static constexpr rep_t mulRep(rep_t a, rep_t b) {
        return rep_t(ubig_t(a) * ubig_t(b) % ubig_t(modulus));
    }

    static constexpr rep_t powRep(rep_t a, rep_t n) {
        return +zmod_t(a).pow(n);
    }

    constexpr zmod_t(const zmod_t&) = default;
    constexpr zmod_t& operator=(const zmod_t&) = default;
    constexpr zmod_t()        : val(0) { }
    constexpr zmod_t(rep_t v) : val(v < modulus ? v : v % modulus) { }

    constexpr rep_t value() const { return val; }

    constexpr bool operator ==(const zmod_t y) const { return val == y.val; }
    constexpr bool operator !=(const zmod_t y) const { return val != y.val; }

    constexpr zmod_t operator + (const zmod_t y) const {
        ubig_t r = ubig_t(val) + ubig_t(y.val); // Could check wrap instead.
        if (r >= modulus) r -= modulus;
        return newUnchecked(rep_t(r));
    }
    constexpr zmod_t operator - (const zmod_t y) const {
        rep_t r = val;
        if (val < y.val) r += modulus;
        return newUnchecked(rep_t(r - y.val));
    }
    constexpr rep_t  operator + () const { return val; }
    constexpr zmod_t operator - () const {
        return newUnchecked(val ? rep_t(modulus - val) : rep_t(0));
    }

    constexpr zmod_t operator * (const zmod_t y) const {
        return newUnchecked(mulRep(val, y.val));
    }
    constexpr zmod_t operator / (const zmod_t y) const {
        return (*this) * y.inv();
    }
    constexpr zmod_t inv(bool check = false) const {
        ubig_t a = val, b = modulus;
        sbig_t s = 1,   t = 0;
        while (b != 0) {
            ubig_t q = a/b, r = a % b;
            a = b; b = r;
            sbig_t u = s - sbig_t(q)*t;
            s = t; t = u;
        }
        if (check && a != 1) throw std::domain_error("Non-invertible element");
        if (s < 0) s += modulus;
        return newUnchecked(rep_t(s));
    }
    constexpr zmod_t pow(rep_t n) const {
        zmod_t a = *this, b = 1;
        while (n) {
            if (n & 1) b = b*a;
            a = a*a;
            n >>= 1;
        }
        return b;
    }
};
///////////////////////////////////////////////////////////////////////////////
///
/// Parameters for fft-friendly prime fields.
///

// Choose p < pow(1, bitsizeof(uint_t)) so no arithmetic overflows.
//
// p = k * 2**n + 1.  g**(2**n) = 1 mod p.  g**q != 1 for q < 2**n.
//
// For now simply require base*base < p.` We illustrate a variety below.

template <typename UInt>
constexpr UInt mulMod(UInt a, UInt b, UInt m) {
    using DUInt = typename uprod_t<UInt>::type;
    return UInt(DUInt(a) * DUInt(b) % DUInt(m));
}

template <typename UInt>
constexpr UInt powMod(UInt a, UInt e, UInt m) {
    UInt r = 1;
    while (e) {
        if (e & 1) r = mulMod(r, a, m);
        a = mulMod(a, a, m);
        e >>= 1;
    }
    return r;
}

template <typename UInt>
constexpr bool isPrimeConstexpr(UInt n) {
    if (n < 4 || (n & 1) == 0) return n == 2 || n == 3;

    constexpr uint64_t smallOddPrimes[] = {
        3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37,
        41, 43, 47, 53, 59, 61, 67, 71, 73, 79
    };
    for (uint64_t p0 : smallOddPrimes) {
        UInt p = UInt(p0);
        if (n == p) return true;
        if (n % p == 0) return false;
    }

    UInt d = n - 1;
    unsigned s = 0;
    while ((d & 1) == 0) d >>= 1, ++s;

    constexpr uint64_t bases[] = {
        2, 325, 9375, 28178, 450775, 9780504, 1795265022
    };

    const UInt nm1 = n - 1;
    for (uint64_t a0 : bases) {
        UInt a = UInt(a0 % uint64_t(n));
        if (a == 0) continue;

        UInt y = powMod(a, d, n);
        if (y == 1) continue;

        for (unsigned t = 1; t < s && y != nm1;
             ++t, y = mulMod(y, y, n)) {}

        if (y != nm1) return false;
    }
    return true;
}

template <typename UInt>
struct FftPrimeInfo {
    UInt     p;
    UInt     g;
    unsigned q;
    unsigned k;
};

template <typename UInt>
consteval unsigned floorLgConst(UInt n) {
    unsigned r = 0;
    while (n >>= 1) ++r;
    return r;
}

template <typename UInt>
consteval unsigned ceilLgConst(UInt n) {
    if (n <= 1) return 0;
    return floorLgConst<UInt>(UInt(n - 1)) + 1;
}

template <typename UInt>
consteval FftPrimeInfo<UInt> findFftPrime() {
    using DUInt = typename uprod_t<UInt>::type;

    constexpr unsigned UIntBitc = CHAR_BIT * sizeof(UInt);
    constexpr DUInt maxValue = DUInt(std::numeric_limits<UInt>::max());

    for (unsigned q = UIntBitc - 1; q >= 1; --q) {
        DUInt twoq = DUInt(1) << q;
        UInt maxK = UInt((maxValue - 1) / twoq);

        for (UInt k = maxK; k >= 1; --k) {
            DUInt pp = DUInt(k) * twoq + 1;
            if (pp > maxValue) continue;

            UInt p = UInt(pp);
            if (!isPrimeConstexpr(p)) continue;

            for (UInt a = 2; a < p; ++a) {
                if (powMod(a, UInt((p - 1) >> 1), p) != p - 1) continue;
                return { p, powMod(a, k, p), q, unsigned(k) };
            }
        }
    }
    return { 0, 0, 0, 0 };
}

template <typename _uint_t>
struct FftPrime {
    using uint_t = _uint_t;
    static constexpr FftPrimeInfo<uint_t> info = findFftPrime<uint_t>();

    static constexpr unsigned q = info.q;
    static constexpr unsigned n = info.q;       // Backward-compatible name.
    static constexpr unsigned k = info.k;
    static constexpr uint_t   p = info.p;
    static constexpr uint_t   g = info.g;       // Primitive 2^q-th root.

    // A coefficient in a plain convolution of inputs of length at most m is
    // bounded by m*(B - 1)^2.  Choose B = 2^b with
    // ceilLg(m) + 2*b <= floorLg(p - 1), which guarantees no reduction mod p.
    static constexpr unsigned safeBaseBitc(size_t m) {
        unsigned mBitc = ceilLg(m ? m : 1);
        unsigned pBitc = floorLg(p - 1);
        return pBitc > mBitc ? (pBitc - mBitc) / 2 : 0;
    }

    static constexpr uint_t safeBase(size_t m) {
        unsigned b = safeBaseBitc(m);
        return b >= CHAR_BIT * sizeof(uint_t) ? 0 : uint_t(1) << b;
    }

    static constexpr unsigned safeBaseBitcForTransform(size_t nfft) {
        return safeBaseBitc(nfft >> 1);
    }

    static constexpr uint_t safeBaseForTransform(size_t nfft) {
        return safeBase(nfft >> 1);
    }

    // Conservative default for the present 64-point demo transforms.
    static constexpr size_t base = safeBaseForTransform(64);
};

///////////////////////////////////////////////////////////////////////////////
///
/// Big integer representation as a vector.
///

template <typename rep_t>
class bigint_t {
    using ubig_t = typename uprod_t<rep_t>::type;
    size_t argc;
    rep_t *argv;
public:
    static const size_t base = FftPrime<rep_t>::base;

    bigint_t(size_t nwords) {
        argc = nwords;
        argv = new rep_t[argc];
        for (unsigned i = 0; i < nwords; i++) argv[i] = 0;
    }
    bigint_t(std::initializer_list<rep_t> v) {
        argc = v.size();
        argv = new rep_t[argc];
        size_t i = 0;
        for (rep_t e : v) argv[i++] = e;
    }

    ~bigint_t() { delete[] argv; }

    size_t size      () const   { return argc; }
    rep_t &operator[](size_t i) { return argv[i]; }

    void copyIn(bigint_t& other) {
        size_t lim = min2(argc, other.argc);
        size_t i = 0;
        for ( ; i < lim;  i++) argv[i] = other.argv[i];
        for ( ; i < argc; i++) argv[i] = 0;
    }
};


///////////////////////////////////////////////////////////////////////////////
//
// In place FFT over arbitrary field by Cooley-Tukey method.
// 
// Generalized from Charles Van Loan "Computational Frameworks 
// for the Fast Fourier Transform" SIAM 1992.
//
// The sin/cos formulation for roots of unity over C has been
// replaced with general fields with 2**n-th roots of unity.
// 
// Stephen M. Watt 2023-11-21.
//
#include <cstdio>
bool db = false;

template <typename _Vec_t, typename _Field_t>
struct InPlaceFFT {

    using Vec_t   = _Vec_t;
    using Field_t = _Field_t;

    // In-place bit reversal permutation.
    // Van Loan Algorithm 1.5.2.
    static void permute(Vec_t & x) {
        size_t   n = x.size();
        unsigned t = ceilLg(n);
        for (size_t k = 0; k < n; k++) {
            size_t j = bitReverse(k, t);
            if (j > k) { Field_t t = x[j]; x[j] = x[k]; x[k] = t; }
        }
    }

    // Check the parameters for FFT.
    static void checkParameters(size_t n, size_t t, Field_t omega) {
        if (db) printf("at w\n");
        if (n != (size_t(1) << t))
            throw std::invalid_argument("Vector length not power of 2.");

        if (db) printf("at x\n");
        Field_t o_nby2{omega.pow(n/2)}, one{1};
        if (db) printf("at y\n");
        if (o_nby2 == one || o_nby2 * o_nby2 != one) {
            if (db)
                printf("omega = %llu, omega**%llu = %llu, omega**%llu = %llu\n",
                   (unsigned long long) +omega,
                   (unsigned long long) n/2, (unsigned long long) +o_nby2,
                   (unsigned long long) n, (unsigned long long) +(o_nby2 * o_nby2));
            throw std::invalid_argument("Omega is wrong order root of 2.");
        }
        if (db) printf("at z\n");
    }

    // In-place Cooley-Tukey FFT.
    // Modified Van Loan Algorithm 1.6.1, 
    // 1. extended to field with primitive 2**n-th root of unity,
    // 2. replaced sin/cos with one multiply in j (middle) loop.
    //    Can do because we have exact multiplication.
 
    static void forwardFFT1(Vec_t &x, Field_t omega, bool check = false) {
        size_t n = x.size(), t = ceilLg(n);
        if (db) printf("at 0\n");
        if (check) checkParameters(n, t, omega);
        permute(x);

        if (db) printf("at 1\n");
        for (unsigned q = 1; q <= t; q++) {
            size_t  L = 1 << q, r = n/L;
            if (db) printf("at 2\n");
            Field_t omegaPow{1}, omegaStep{omega.pow(r)};
            if (db) printf("at 3\n");
            for (size_t j = 0; j < L/2; j++) {
                if (j > 0) omegaPow = omegaPow * omegaStep;
                for (size_t k = 0; k < r; k++) {
                    size_t  kLj  = k*L+j;
                    Field_t tau  = omegaPow * x[kLj + L/2];
                    x[kLj + L/2] = x[kLj] - tau;
                    x[kLj]       = x[kLj] + tau;
                }
            }
        }
    }

    // In-place Cooley-Tukey FFT.
    // Modified Van Loan Algorithm 1.6.2, 
    // 1. extended to field with primitive 2**n-th root of unity,
    // 2. avoided wlong work space by computing omega power in j (inner) loop
    //    and doing one multiply in each j iteration.
    //    The extra multiplication allows a stride of 1 with no extra storage.
 
    static void forwardFFT2(Vec_t &x, Field_t omega, bool check = false) {
        size_t n = x.size(), t = ceilLg(n);
        if (check) checkParameters(n, t, omega);
        permute(x);

        for (unsigned q = 1; q <= t; q++) {
            size_t  L = 1 << q, r = n/L;
            for (size_t k = 0; k < r; k++) {
                Field_t omegaPow{1}, omegaStep{omega.pow(r)};
                for (size_t j = 0; j < L/2; j++) {
                    if (j > 0) omegaPow = omegaPow * omegaStep;
                    size_t  kLj  = k*L+j;
                    Field_t tau  = omegaPow * x[kLj + L/2];
                    x[kLj + L/2] = x[kLj] - tau;
                    x[kLj]       = x[kLj] + tau;
                }
            }
        }
    }


    // Inverse FFT
    static void inverseFFT(void (*forward)(Vec_t&, Field_t, bool),
                           Vec_t& x, Field_t omega, bool check = false)
    {
        size_t  n    = x.size();
        Field_t nInv = Field_t(n).inv();

        forward(x, omega.inv(), check);
        for (size_t i = 0; i < n; i++) x[i] = nInv * x[i];
    }

    static void inverseFFT1(Vec_t& x, Field_t omega, bool check = false) {
        inverseFFT(forwardFFT1, x, omega, check);
    }
    static void inverseFFT2(Vec_t& x, Field_t omega, bool check = false) {
        inverseFFT(forwardFFT2, x, omega, check);
    }
};

///////////////////////////////////////////////////////////////////////////
///
/// Testing code
///

#include <iostream>
#include <cstdio>

template <typename V>
void printVec(const char *name, V& v, size_t nPerLine = 16) {
    size_t n = v.size();
    printf("%s = [", name);
    for (size_t i = 0; i < n; i++) {
        printf("%llu", (long long unsigned) +v[i]);
        printf("%s", i==n-1 ? "" : (i+1)%nPerLine == 0 ? ",\n      " : ", ");
    }
    printf("]\n");
}

void checkUtils() {
    for (unsigned n = 0; n < 12; n++)
        printf("n= %2u, ceilLg(n)= %u, is2pow= %d\n", n, ceilLg(n), is2pow(n));
}

template <typename uint_t>
void checkBase() {
    // Use printf so we don't have to change back from hex.
    printf("Info for integers with %d bits:\n", CHAR_BIT * int(sizeof(uint_t)));
    printf("q    = %u\n",     FftPrime<uint_t>::q);
    printf("k    = %u\n",     FftPrime<uint_t>::k);
    printf("p    = %llu\n",   (unsigned long long) FftPrime<uint_t>::p);
    printf("g    = %llu\n",   (unsigned long long) FftPrime<uint_t>::g);
    printf("Base = %llu\n",   (unsigned long long) FftPrime<uint_t>::base);
    printf("     = %#0llx\n", (unsigned long long) FftPrime<uint_t>::base);
}

template <typename uint_t>
void checkZmod() {
    using Zp = zmod_t<uint_t, FftPrime<uint_t>::p>;
    uint_t checkLimit = Zp::modulus + 4;

    std::cout << "Checking Z mod "<< Zp::modulus << "\n";

    // This checks all of the operations on Zp:
    for (uint_t i = 0; i < checkLimit; i++) {
        Zp lol = Zp(101),           one = Zp(1);
        Zp a   = lol.pow(i).inv(),  b = Zp(i);

        if (!(a == lol.inv().pow(i)))
            std::cout << "Error: bad power "<< i << ".\n";
        if (a - b != a+(-b))
            std::cout << "Error: bad sum "  << i <<".\n";
        if (b / a != b*a.inv())
            std::cout << "Error: bad mul "  << i <<".\n";
        if (lol.inv().pow(i)*lol.pow(i) != one)
            std::cout << "Error: bad inv "  << i << ".\n";
        if (a*a != -Zp(1) && (a+a.inv()).inv() != a/(a.pow(2) + 1))
            std::cout << "Error: bad math " << i <<".\n";
    }
}

template <typename uint_t, typename VFp, typename Fp>
void checkFFT_single(void (*fft) (VFp&, Fp, bool), void (*ift) (VFp&, Fp, bool),
                     size_t n, uint_t *v1, uint_t *v2, uint_t *v3)
{
    using Prime = FftPrime<uint_t>;

    if (db) printf("at A\n");
    if (Fp::modulus != Prime::p) throw std::logic_error("Moduli don't match.");
    if (db) printf("at B\n");

    Fp     g   = Fp(Prime::g).pow((uint_t) 1 << (Prime::n - ceilLg(n)));
    Fp   one   = Fp(Prime::g).pow((uint_t) 1 << Prime::n);
    printf("Cosmin: one: %d\n", one == zmod_t<uint_t, FftPrime<uint_t>::p>::newUnchecked(1));
    printf("n  = %d\n",   (int) n);
    printf("p  = %llu\n", (unsigned long long) Prime::p);
    printf("g  = %llu\n", (unsigned long long) Prime::g);

    VFp f1(n), f2(n), f3(n);
    for (size_t i = 0; i < n; i++) { f1[i] = Fp(v1[i]); f2[i] = Fp(v2[i]); }
    printVec("f1", f1);
    printVec("f2", f2);

    if (db) printf("at C\n");
    fft(f1, g, true);
    fft(f2, g, true);
    if (db) printf("at D\n");
    for (size_t i = 0; i < n; i++) f3[i] = f1[i] * f2[i];
    printVec("f1", f1, 8);
    printVec("f2", f2, 8);
    printVec("f3", f3, 8);

    ift(f3, g, true);
    printVec("f3", f3, 8);
    int errs = 0;
    for (size_t i = 0; i < n; i++) if (+f3[i] != v3[i]) errs++;
    if (!errs) printf("OK!\n"); else printf("Not OK: %d errors\n", errs);
}

template <typename uint_t>
struct fftData {
    size_t n;
    uint_t *in1, *in2, *out;
}; 

// Test data with coefficients below 100.
const size_t n_16 = 16;
uint16_t in1_16[] = { 38,  0, 44, 87,  6, 45, 22, 93, 0, 0, 0, 0, 0, 0, 0, 0 };
uint16_t in2_16[] = { 80, 18, 62, 90, 17, 96, 27, 97, 0, 0, 0, 0, 0, 0, 0, 0 };
uint16_t out_16[] = { 3040,    684,  5876, 11172,  5420, 16710, 12546, 20555,
                      16730, 15704, 21665,  5490, 13887,  4645,  9021,0 };

// Test data with coefficients below 2**15.
const size_t n_32 = 16;
uint32_t in1_32[] =
    { 11400, 28374, 23152, 9576, 29511, 20787, 13067, 14015, 0, 0, 0, 0, 0, 0, 0, 0 };
uint32_t in2_32[] =
    { 30268, 20788, 8033, 15446, 26275, 11619, 2494, 7016, 0, 0, 0, 0, 0, 0, 0, 0 };
uint32_t out_32[] =
    { 345055200, 1095807432, 1382179648, 1175142886, 2016084656, 2555168834,
      2179032777, 1990011337, 1860865174, 1389799087, 942120918, 778961552,
      341270975, 126631482, 98329240, 0 };

// Legacy stress data with coefficients below 10**9.
// This is larger than the worst-case safe radix for 32-by-32 products,
// but these particular coefficients have exact convolution values below p.
const size_t n_64 = 64;
uint64_t in1_64[] =
    { 33243586, 638827078, 767661659, 778933286, 790244973, 910208076, 425757125,
      478004096, 153380495, 205851834, 668901196, 15731080, 899763115, 551605421,
      181279081, 600279047, 711828654, 483031418, 737709105, 20544909, 609397212,
      201989947, 215952988, 206613081, 471852626, 889775274, 992608567, 947438771,
      969970961, 676943009, 934992634, 922939225, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
      0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
uint64_t in2_64[] =
    { 194132110, 219972873, 66644114, 902841100, 565039275, 540721923, 810650854,
      702680360, 147944788, 859947137, 59055854, 288190067, 537655879, 836782561,
      308822170, 315498953, 417177801, 640439652, 198304612, 525827778, 115633328,
      285831984, 136721026, 203065689, 884961191, 222965182, 735241234, 746745227,
      667772468, 739110962, 610860398, 965331182, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
      0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
uint64_t out_64[] =
    { 6453647494146460ull, 131329535698517158ull, 291767894660778388ull, 392668443347293259ull,
      971459521481104784ull, 1474458811520325621ull, 1844928110064910283ull, 2357021332184901128ull,
      2928892267161886295ull, 2725517850003984528ull, 3202505799926570519ull, 2918543444592941968ull,
      2772488376791744089ull, 3248633108357294538ull, 3254615389814072180ull, 3638020871734883400ull,
      4234500959408323911ull, 3969469665294621400ull, 4619130231968496282ull, 5096077502870158718ull,
      4336533856539100138ull, 5209839744009655657ull, 4714049261309105276ull, 4641949287975962005ull,
      4697611191513126706ull, 5169642590904042541ull, 5042014441033063663ull, 5886121509873503369ull,
      6327553689853943469ull, 8206370002759863896ull, 7895046848443058778ull, 9325011234030909111ull,
      9083538667800418717ull, 9372846476793959029ull, 9336925067255678973ull, 7698294963100235844ull,
      7661068367068468148ull, 7085016855226725381ull, 6092795109794820494ull, 6460370604495787040ull,
      6227809161471172575ull, 6134991762230543567ull, 6115686345679401289ull, 6295909328688435638ull,
      6144116658660451946ull, 4774278962218975127ull, 4844372253026037889ull, 4614611274421039836ull,
      3944115800695200119ull, 3877068415832542765ull, 3375534600145876311ull, 3739051895812367546ull,
      3787681810231019302ull, 3846806706428246918ull, 4394607696112316482ull, 4612617727752223882ull,
      4211987776447735333ull, 4082693161306839314ull, 3321007834415954245ull, 2657237599459774692ull,
      1906778666014199420ull, 1466364566853824938ull, 890942012983413950ull, 0 };

template <> struct fftData<uint16_t> {
    size_t   n = n_16;
    uint16_t *in1 = in1_16, *in2 = in2_16, *out = out_16;
};
template <> struct fftData<uint32_t> {
    size_t   n = n_32;
    uint32_t *in1 = in1_32, *in2 = in2_32, *out = out_32;
};
template <> struct fftData<uint64_t> {
    size_t   n = n_64;
    uint64_t *in1 = in1_64, *in2 = in2_64, *out = out_64;
};

template <typename uint_t>
void checkFFT() {
    using Fp  = zmod_t<uint_t, FftPrime<uint_t>::p>;
    using VFp = bigint_t<Fp>;
    using FFT = InPlaceFFT<VFp, Fp>;

    fftData<uint_t> d;

    printf("Testing FFT1\n");
    checkFFT_single(FFT::forwardFFT1, FFT::inverseFFT1, d.n, d.in1, d.in2, d.out);

    printf("Testing FFT2\n");
    checkFFT_single(FFT::forwardFFT2, FFT::inverseFFT2, d.n, d.in1, d.in2, d.out);
}


int main(int argc, char **argv) {
    (void) argc;
    (void) argv;
    checkUtils();

//    checkBase<uint16_t>();
//    checkBase<uint32_t>();
//    checkBase<uint64_t>();

//    checkZmod<uint16_t>();
//    checkZmod<uint32_t>();

//    checkFFT <uint16_t>();
    checkFFT <uint32_t>();
db = true;
//    checkFFT <uint64_t>();

    return EXIT_SUCCESS;
}
