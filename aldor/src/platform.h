/*****************************************************************************
 *
 * platform.h: Identify the supported Aldor compilation environment.
 *
 ****************************************************************************/

#ifndef _PLATFORM_H_
#define _PLATFORM_H_

/*
 * Supported hosts:
 *   Linux:   GCC or Clang; x86-64, AArch64, RISC-V64
 *   macOS:   GCC or Clang; x86-64, AArch64
 *   Windows: Cygwin GCC/Clang; MinGW GCC/Clang; MSVC
 *            (Windows targets are presently x86-64 only.)
 *
 * This is the only hand-written Aldor header which interprets compiler
 * predefined environment macros.  Later layers use OS_*, ENV_*, CC_* and
 * HW_* properties defined here.
 */

/* ---------- operating-system / runtime environment ---------- */
#if defined(__CYGWIN__)
# define OS_WINDOWS 1
# define ENV_CYGWIN 1
# define CONFIG "Win64 Cygwin"
# define CONFIGSYS "win64cygwin"
#elif defined(__MINGW32__) || defined(__MINGW64__)
# define OS_WINDOWS 1
# define ENV_MINGW 1
# define CONFIG "Win64 MinGW"
# define CONFIGSYS "win64mingw"
#elif defined(_WIN32)
# define OS_WINDOWS 1
# define ENV_MSVC 1
# define CONFIG "Win64 MSVC ABI"
# define CONFIGSYS "win64msvc"
#elif defined(__APPLE__) && defined(__MACH__)
# define OS_UNIX 1
# define OS_MAC_OSX 1
# define ENV_POSIX 1
# define CONFIG "macOS"
# define CONFIGSYS "macOSX"
#elif defined(__linux__)
# define OS_UNIX 1
# define OS_LINUX 1
# define ENV_POSIX 1
# define CONFIG "LINUX"
# if defined(__LP64__) && __SIZEOF_POINTER__ == 8 && __SIZEOF_LONG__ == 8
#  define CONFIGSYS "linux64"
# else
#  define CONFIGSYS "linux"
# endif
#else
# error "Unsupported Aldor operating-system environment"
#endif

#if defined(OS_MAC_OSX) || (defined(OS_LINUX) && defined(__LP64__))
# define OS_VM_ARENA 1
#endif

/* ---------- compiler family ---------- */
#if defined(__clang__)
# define CC_CLANG 1
# define CC_VERSION_MAJOR __clang_major__
# define CC_VERSION_MINOR __clang_minor__
# define CC_VERSION_PATCH __clang_patchlevel__
# if defined(__apple_build_version__)
#  define CC_APPLE_CLANG 1
#  define CC_APPLE_BUILD __apple_build_version__
# endif
#elif defined(__GNUC__)
# define CC_GCC 1
# define CC_VERSION_MAJOR __GNUC__
# define CC_VERSION_MINOR __GNUC_MINOR__
# define CC_VERSION_PATCH __GNUC_PATCHLEVEL__
#elif defined(_MSC_VER)
# define CC_MSVC 1
# define CC_VERSION_MAJOR (_MSC_VER / 100)
# define CC_VERSION_MINOR (_MSC_VER % 100)
# define CC_VERSION_PATCH 0
#else
# error "Unsupported Aldor C/C++ compiler"
#endif

#ifndef __has_attribute
# define __has_attribute(x) 0
#endif

/* Optional optimization hints belong here, not in ordinary implementations. */
#if __has_attribute(noinline)
# define NoInlinePlease __attribute__((__noinline__))
#elif defined(CC_MSVC)
# define NoInlinePlease __declspec(noinline)
#else
# define NoInlinePlease
#endif
#if __has_attribute(cold)
# define ColdPlease __attribute__((__cold__))
#else
# define ColdPlease
#endif

/* Preserve small shared expressions even in unoptimized generated C. */
#if __has_attribute(always_inline)
# define AlwaysInlinePlease __attribute__((__always_inline__))
#else
# define AlwaysInlinePlease
#endif

/* Compatibility spelling for existing interpreter dispatch annotations. */
#define ALDOR_NOINLINE NoInlinePlease

/* Mandatory-tail capability for the interpreter's C++ bridge. Keep this
 * feature query in the portability layer, independent of compiler family. */
#if __has_attribute(musttail)
# define CC_HAS_C_MUSTTAIL 1
#else
# define CC_HAS_C_MUSTTAIL 0
#endif

#define CC_VERSION_ENCODE(MAJ, MIN, PAT) \
        ((MAJ) * 1000000 + (MIN) * 1000 + (PAT))
#define CC_VERSION_NUMBER \
        CC_VERSION_ENCODE(CC_VERSION_MAJOR, CC_VERSION_MINOR, CC_VERSION_PATCH)
#define CC_VERSION_AT_LEAST(MAJ, MIN, PAT) \
        (CC_VERSION_NUMBER >= CC_VERSION_ENCODE((MAJ), (MIN), (PAT)))

/* ---------- architecture ---------- */
#if defined(OS_WINDOWS)
# if defined(__x86_64__) || defined(_M_X64)
#  define HW_X86_64 1
# else
#  error "Unsupported Aldor Windows architecture (x86-64 required)"
# endif
#elif defined(OS_MAC_OSX)
# if defined(__x86_64__)
#  define HW_X86_64 1
# elif defined(__aarch64__) || defined(__arm64__)
#  define HW_ARM64 1
# else
#  error "Unsupported Aldor macOS architecture"
# endif
#elif defined(OS_LINUX)
# if defined(__x86_64__)
#  define HW_X86_64 1
# elif defined(__aarch64__)
#  define HW_ARM64 1
# elif defined(__riscv) && defined(__SIZEOF_POINTER__) && (__SIZEOF_POINTER__ == 8)
#  define HW_RISCV64 1
# else
#  error "Unsupported Aldor Linux architecture"
# endif
#endif

/* Machine arithmetic capabilities. Optional ISA is selected only by the
 * native compiler's target options. The override is for regression probes only,
 * not a distribution/build profile or runtime dispatch mechanism. */
#ifndef __has_builtin
# define __has_builtin(x) 0
#endif
#ifndef __has_extension
# define __has_extension(x) 0
#endif
/* No-output GNU asm goto is needed only by optional native branch selection.
 * Keep capability knowledge here, rather than inferring it in GenC or from
 * the target arithmetic width. Older compilers retain ordinary C branches. */
#if (defined(CC_CLANG) && __has_extension(gnu_asm_goto_with_outputs)) || \
    (defined(CC_GCC) && CC_VERSION_MAJOR>=5)
# define CC_HAS_ASM_GOTO 1
#else
# define CC_HAS_ASM_GOTO 0
#endif
#if !defined(ALDOR_MACHINEOPS_TEST_PORTABLE)
# if (defined(CC_GCC) || defined(CC_CLANG)) && __SIZEOF_LONG_LONG__ == 8
#  if !defined(HW_RISCV64) || defined(__riscv_zbb)
#   define CC_HAS_COUNT64 1
#  endif
#  define CC_HAS_BSWAP64 1
# endif
# if defined(CC_CLANG) || (defined(CC_GCC) && \
     ((defined(HW_ARM64) && defined(__ARM_NEON)) || defined(__POPCNT__) || defined(__riscv_zbb)))
#  define CC_HAS_POPCOUNT64 1
# endif
# if __has_builtin(__builtin_bitreverse64)
#  define CC_HAS_BITREVERSE64 1
# endif
# if __has_builtin(__builtin_addcll) && __has_builtin(__builtin_subcll) && __SIZEOF_LONG_LONG__ * __CHAR_BIT__ == 64
#  define CC_HAS_CARRY64 1
# endif
# if defined(CC_GCC) && defined(HW_ARM64)
#  define CC_HAS_ARM_RBIT64 1
# endif
# if defined(HW_X86_64) && defined(__BMI2__) && (defined(CC_GCC) || defined(CC_CLANG))
#  define CC_HAS_BMI2_64 1
# endif
# if defined(__SIZEOF_INT128__) && __SIZEOF_INT128__ == 16
#  define CC_HAS_UINT128 1
# endif
# if defined(HW_X86_64) && !defined(ENV_MSVC) && (defined(CC_GCC) || defined(CC_CLANG))
#  define CC_HAS_X86_DIVQ 1
# endif
#endif
#ifndef CC_HAS_COUNT64
# define CC_HAS_COUNT64 0
#endif
#ifndef CC_HAS_BSWAP64
# define CC_HAS_BSWAP64 0
#endif
#ifndef CC_HAS_POPCOUNT64
# define CC_HAS_POPCOUNT64 0
#endif
#ifndef CC_HAS_BITREVERSE64
# define CC_HAS_BITREVERSE64 0
#endif
#ifndef CC_HAS_ARM_RBIT64
# define CC_HAS_ARM_RBIT64 0
#endif
#ifndef CC_HAS_BMI2_64
# define CC_HAS_BMI2_64 0
#endif
#ifndef CC_HAS_UINT128
# define CC_HAS_UINT128 0
#endif
#ifndef CC_HAS_X86_DIVQ
# define CC_HAS_X86_DIVQ 0
#endif
#ifndef CC_HAS_CARRY64
# define CC_HAS_CARRY64 0
#endif

/* All currently supported targets are little-endian. */
#define HW_LITTLE_ENDIAN 1

#if defined(BOMB)
# define OS_Has_License BOMB
#endif

#endif /* !_PLATFORM_H_ */
