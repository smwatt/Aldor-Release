#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI

fluid channel: SI;
readBoundChannel(): SI == channel
bindChannel(value: SI): SI == {
    fluid channel: SI := value;
    readBoundChannel()
}
