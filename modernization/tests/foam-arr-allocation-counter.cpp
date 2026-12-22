// Test instrumentation only; no production FOAM operations are replaced.
// gc-stats constructs an alist and perturbs the allocation being measured.
#include <libguile.h>
#include <gc/gc.h>

static SCM allocationCounter()
{
    GC_word total;
    GC_get_heap_usage_safe(nullptr, nullptr, nullptr, nullptr, &total);
    // Return an immediate fixnum, including on the measurement's first call.
    // Use unsigned arithmetic: Guile's signed-bound macro shifts a negative.
    constexpr GC_word limit = (GC_word{1} << (SCM_I_FIXNUM_BIT - 1)) - 1;
    if (total > limit)
        scm_misc_error("arr-allocation-counter", "counter exceeds fixnum range", SCM_EOL);
    return scm_from_size_t(total);
}

// The counter covers every thread. Run pending finalizers outside the
// measurement so that their allocations cannot be charged to an Arr loop.
static SCM automaticFinalization(SCM enabled)
{
    int previous = scm_set_automatic_finalization_enabled(scm_to_bool(enabled));
    scm_run_finalizers();
    return scm_from_bool(previous);
}

extern "C" void init_arr_allocation_counter()
{
    scm_c_define_gsubr("arr-automatic-finalization!", 1, 0, 0,
                       reinterpret_cast<scm_t_subr>(automaticFinalization));
    scm_c_define_gsubr("arr-allocation-counter", 0, 0, 0,
                       reinterpret_cast<scm_t_subr>(allocationCounter));
}
