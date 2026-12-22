! Real legacy Fortran ABI provider: by-reference arguments and actual callbacks.
module b435_state
 integer :: nx=0,ny=0
end module
function x(f,n,g) result(answer)
 use b435_state
 use iso_c_binding, only: c_long
 integer(c_long) :: answer,n,k
 complex :: z
 real :: s
 double precision :: f,v
 external f,g
 if(n /= 1_c_long) stop 71
 nx=nx+1
 k=7_c_long
 z=cmplx(3.0,4.0)
 s=1.25
 v=f(k,z)
 if(nx <= 3 .and. v /= 99.9d0) stop 72
 if(nx == 4 .and. v /= 3.75d0) stop 73
 call g(s,'callback')
 if(nx == 4 .and. ny /= 1) stop 74
 answer=42_c_long
end function
double precision function y(n,z)
 use b435_state
 use iso_c_binding, only: c_long
 integer(c_long) :: n
 complex :: z
 if(n /= 7_c_long .or. real(z) /= 3.0 .or. aimag(z) /= 4.0) stop 75
 ny=ny+1
 y=3.75d0
end function
