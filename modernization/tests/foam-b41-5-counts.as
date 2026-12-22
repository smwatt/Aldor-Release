#pile
#include "axllib.as"
import from SingleInteger, DomainName
recordName(T: Tuple Type): DomainName == typeName(Record T)
print << recordName() << newline
print << recordName(SingleInteger) << newline
print << recordName(SingleInteger, String) << newline
print << "B41.5 COUNTS PASS" << newline
