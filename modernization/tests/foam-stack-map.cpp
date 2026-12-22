/* Cross-check the real Darwin mapper against the current pthread stack.
 * No entry-point registration is supplied to the runtime. */
#include "axlgen0.h"
#include "opsys.h"
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <mach/vm_region.h>
#include <mach/vm_statistics.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#ifdef ALDOR_STACK_MAP_FAULT
static unsigned mapFault;
static kern_return_t checkedRegion(vm_map_read_t task, mach_vm_address_t *address,
    mach_vm_size_t *size, vm_region_flavor_t flavor, vm_region_info_t info,
    mach_msg_type_number_t *count, mach_port_t *object)
{
    if ((mapFault==1 && flavor==VM_REGION_EXTENDED_INFO) ||
        (mapFault==3 && flavor==VM_REGION_BASIC_INFO_64)) return KERN_FAILURE;
    kern_return_t result=mach_vm_region(task,address,size,flavor,info,count,object);
    if (mapFault==2 && flavor==VM_REGION_EXTENDED_INFO && result==KERN_SUCCESS)
        ++*address;
    return result;
}
#define mach_vm_region checkedRegion
#include "opsys.cpp"
#undef mach_vm_region
#endif

static unsigned checks;
static uintptr_t customLow, customHigh;
static void require(bool condition, const char *message)
{
    ++checks;
    if (!condition) { fprintf(stderr, "STACK MAP FAIL %s\n", message); exit(1); }
}

static void *checkMap(void *)
{
    uintptr_t sp = (uintptr_t)&sp;
    uintptr_t top = (uintptr_t)pthread_get_stackaddr_np(pthread_self());
    size_t size = pthread_get_stacksize_np(pthread_self());
    require(size && top-size <= sp && sp < top, "pthread bounds");
    bool current = false;
    bool prefix = !customLow, suffix = !customHigh;
    for (auto mm = osMemMap(OSMEM_STACK|OSMEM_IDATA|OSMEM_DDATA);
         (*mm)->use != OSMEM_END; ++mm) {
        uintptr_t lo = (uintptr_t)(*mm)->lo, hi = (uintptr_t)(*mm)->hi;
        require(lo < hi, "nonempty range");
        if (customLow && lo <= customLow && customLow < hi) {
            require((*mm)->use == OSMEM_DDATA, "custom stack prefix retained");
            prefix = true;
        }
        if (customHigh && lo <= customHigh && customHigh < hi) {
            require((*mm)->use == OSMEM_DDATA, "custom stack suffix retained");
            suffix = true;
        }
        if (lo <= sp && sp < hi) {
            require((*mm)->use == OSMEM_STACK, "current stack admitted");
            require(hi <= top, "current stack clipped");
            current = true;
        }
        if ((*mm)->use != OSMEM_STACK || (lo < top && hi > top-size)) continue;
        mach_vm_address_t address = lo;
        mach_vm_size_t extent;
        vm_region_extended_info_data_t info;
        mach_msg_type_number_t count = VM_REGION_EXTENDED_INFO_COUNT;
        mach_port_t object = MACH_PORT_NULL;
        kern_return_t kr = mach_vm_region(mach_task_self(), &address, &extent,
            VM_REGION_EXTENDED_INFO, (vm_region_info_t)&info, &count, &object);
        require(kr == KERN_SUCCESS && address <= lo &&
                info.user_tag == VM_MEMORY_STACK, "no invented stack interval");
        if (object != MACH_PORT_NULL) mach_port_deallocate(mach_task_self(), object);
    }
    require(current, "active stack present");
    require(prefix && suffix, "persistent storage around custom stack present");
    return nullptr;
}

int main()
{
#ifdef ALDOR_STACK_MAP_FAULT
    for (mapFault=1;mapFault<=3;++mapFault)
        require(osMemMap(OSMEM_STACK)==nullptr,"failed metadata is not foreign-root permission");
    mapFault=0;
#endif
    checkMap(nullptr);
    pthread_t worker;
    require(pthread_create(&worker, nullptr, checkMap, nullptr) == 0, "worker create");
    require(pthread_join(worker, nullptr) == 0, "worker join");
    /* A caller-provided stack need not carry Mach's VM_MEMORY_STACK tag. */
    size_t size = 1024*1024;
    void *stack = nullptr;
    require(posix_memalign(&stack, 16384, size+32768) == 0, "custom stack allocation");
    customLow = (uintptr_t)stack;
    customHigh = customLow+16384+size;
    pthread_attr_t attributes;
    require(pthread_attr_init(&attributes) == 0, "attributes init");
    require(pthread_attr_setstack(&attributes, (char *)stack+16384, size) == 0, "custom stack setup");
    require(pthread_create(&worker, &attributes, checkMap, nullptr) == 0, "custom worker create");
    require(pthread_join(worker, nullptr) == 0, "custom worker join");
    require(pthread_attr_destroy(&attributes) == 0, "attributes destroy");
    free(stack);
    printf("STACK MAP PASS %u\n", checks);
}
