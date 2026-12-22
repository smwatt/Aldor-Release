#include "axllib"
#library L "left.ao"
#library R "right.ao"
import from L,R,SingleInteger;
define Readable:Category==with{read:%->SingleInteger;}
D:Marker(Readable)==add{marker:SingleInteger==7;read(x:%):SingleInteger==42;}
