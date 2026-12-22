/* Independent emitted-code witness. No allocator or runtime state is involved. */
#include "foamc_boxflo.h"

FoamBoxWord rep1_boxflo_box(uint64_t bits)
{
        FoamBoxWord box = 0;
        return foamBoxOfFloBits(bits, &box) == FOAM_BOX_OK ? box : UINT64_MAX;
}
uint64_t rep1_boxflo_unbox(FoamBoxWord box)
{
        uint64_t bits = 0;
        return foamBoxAsFloBits(box, &bits) ? bits : UINT64_MAX;
}
double rep1_boxflo_chain(double a, double b, double c)
{
        return foamc_boxflo_add(foamc_boxflo_mul(a, b), c);
}
double rep1_boxflo_arithmetic(unsigned op, double a, double b)
{
        switch (op) {
        case 0: return foamc_boxflo_add(a, b);
        case 1: return foamc_boxflo_sub(a, b);
        case 2: return foamc_boxflo_mul(a, b);
        default: return foamc_boxflo_div(a, b);
        }
}
void rep1_boxflo_discarded(double a, double b)
{
        (void) foamc_boxflo_add(a, b);
        (void) foamc_boxflo_sub(a, b);
        (void) foamc_boxflo_mul(a, b);
        (void) foamc_boxflo_div(a, b);
}
