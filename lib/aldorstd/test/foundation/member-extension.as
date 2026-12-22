#include "axllib"
#library Domain "member-domain.ao"
import from Domain;
-- Reuse the original exports, with the original representation. The inherited
-- default belongs to the later layer rather than the elementary domain.
extend FoundationCounter:FoundationPlus == FoundationCounter add {};
