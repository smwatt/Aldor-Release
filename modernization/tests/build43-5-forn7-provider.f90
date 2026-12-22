! Real legacy Fortran ABI provider: by-reference arguments and actual callbacks.
module b435_state
 integer :: nx=0,ny=0
end module
complex function x()
 use b435_state
 nx=nx+1
 x=cmplx(3.25,-4.5)
end function
subroutine y(f)
 use b435_state
 complex :: f,z,xl1
 external f,xl1
 z=f()
 ny=ny+1
 if(ny == 1) then
  if(real(z) /= 99.9 .or. aimag(z) /= 99.9) stop 81
 else if(ny == 2) then
  if(real(z) /= 3.25 .or. aimag(z) /= -4.5 .or. nx /= 4) stop 82
  z=xl1()
  if(real(z) /= 99.9 .or. aimag(z) /= 99.9) stop 83
 else
  stop 84
 end if
end subroutine
