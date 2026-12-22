#include "axllib"
-- Existing exported expression macros; the free names bind in the consumer.
macro {
        export {
                Lang1Three == a + b + c;
                Lang1Grouped == (a + b) + c;
                Lang1Prefix == (+)((+)(a, b), c);
                Lang1Pack == (: input :);
                Lang1Type == TypeOf(input);
        }
}
