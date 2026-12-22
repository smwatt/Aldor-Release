#include "foam_c.h"

#include <atomic>
#include <barrier>
#include <thread>

static std::barrier rendezvous(3);
static std::atomic<int> failures{0};

static void *saveMarker(void) { return nullptr; }
static void restoreMarker(void *) { }

static void worker(unsigned id)
{
        fiRegisterStateFns(saveMarker, restoreMarker);
        struct fiFluidStack fluidStorage{};
        FiFluidStack fluid = &fluidStorage;
        FiStateBox state{};
        struct _FiClos closure{};
        FiClos handler = &closure;

        fiThreadState.fluidStack = fluid;
        fiThreadState.stateChain = &state;
        fiThreadState.exceptionHandlers[0] = handler;
        fiThreadState.argBuffer[0] = id + 41;
        rendezvous.arrive_and_wait();

        for (unsigned i = 0; i < 100000; ++i) {
                if (fiThreadState.fluidStack != fluid ||
                    fiThreadState.stateChain != &state ||
                    fiThreadState.exceptionHandlers[0] != handler ||
                    fiThreadState.argBuffer[0] != id + 41)
                        failures.fetch_add(1, std::memory_order_relaxed);
        }
        rendezvous.arrive_and_wait();
}

int main()
{
        std::thread a(worker, 0), b(worker, 1), c(worker, 2);
        a.join(); b.join(); c.join();
        return failures.load(std::memory_order_relaxed) == 0 ? 0 : 1;
}
