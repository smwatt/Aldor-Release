#pile
#include "axllib.as"
import from SingleInteger, Character, Array Character

-- Minimal control for the imported-fluid-output interpreter failure. This
-- contains no fluid binding: initializing an empty array alone distinguishes
-- the interpreter's option-on closure bridge from fluid restoration.
first: Array Character := empty(0);
