---- span-rep.as: Private shared descriptor layout. This is not a
---- storage/access interface.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Private shared descriptor layout. This is not a storage/access interface.
-- Used only to scalarize the existing span before out-of-line recursion.
StorageSpanRep(E) ==> Record(data:NewArray(E),first:Index,last:Index);
