#include "axllib"
define Small:Category==with{0:%;}
define Rich:Category==Small with{1:%;}
needsRich(R:Rich):Boolean==true;
functionTrial(R:Small):Boolean=={
    if R has Rich then needsRich R else false;
}
constantTrial(R:Small):with{check?:()->Boolean;}==add{
    if R has Rich then {
        local answer:Boolean==needsRich R;
        check?():Boolean==answer;
    }
    else check?():Boolean==false;
}
