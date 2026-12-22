#pile
#include "axllib"
macro SI == SingleInteger

Captured: with {
        left: () -> SI;
        answer: () -> SI;
} == add {
        local x: SI := 11;
        local y: SI := 42;
        left(): SI == x;
        answer(): SI == y;
}
