/*
 * Explore memory layout.
 */

#include "cport.h"
#if defined(OS_MAC_OSX)
# include <malloc/malloc.h>
#endif

extern char **environ;
extern int main(void);
extern void mapper(int *a0);

int	zeros[1024];
int	ones [16] = {1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1};

void
mapper(int *a0)
{
	int	l1;
	int	*a1;
#if !defined(OS_MAC_OSX)
	char	*s0, *s1;
#endif
	char	*m;

	a1 = &l1;
#if !defined(OS_MAC_OSX)
	s0 = (char*)sbrk(0);
#endif
	m  = malloc(100);
	if (!m) { perror("malloc"); exit(EXIT_FAILURE); }
#if !defined(OS_MAC_OSX)
	s1 = (char*)sbrk(0);
#endif
	
	printf("%#lx = fn malloc\n",   (unsigned long) malloc);
	printf("\n");
	printf("%#lx = fn mapper\n",   (unsigned long) mapper);
	printf("%#lx = fn main\n",     (unsigned long) main);
	printf("\n");
	printf("%#lx = ones\n",        (unsigned long) ones);
	printf("\n");
	printf("%#lx = zeros\n",       (unsigned long) zeros);
	printf("\n");
#if !defined(OS_MAC_OSX)
	printf("%#lx = sbrk(0)\n",     (unsigned long) s0);
#endif
	printf("%#lx = malloc(100)\n", (unsigned long) m);
#if defined(OS_MAC_OSX)
        /* Darwin malloc uses zones, independently of its deprecated legacy
         * program break. Query the actual block's allocator and capacity. */
        printf("%#lx = malloc zone\n", (unsigned long)malloc_zone_from_ptr(m));
        printf("%zu = malloc usable bytes\n", malloc_size(m));
#else
	printf("%#lx = sbrk(0)\n",     (unsigned long) s1);
#endif
	printf("\n");
	printf("%#lx = &l1\n",         (unsigned long) a1);
	printf("%#lx = &l0\n",         (unsigned long) a0);
	printf("%#lx = environ\n",     (unsigned long) environ);
	free(m);
}

int
main(void)
{
	int	l0;
	mapper(&l0);
	return 0;
}
