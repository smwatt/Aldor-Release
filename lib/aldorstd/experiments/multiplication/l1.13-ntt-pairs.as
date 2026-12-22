 -- Fuse two adjacent radix-two stages. The four local field values replace
 -- the intermediate memory round trip; the root table and DFT are unchanged.
 -- If q=size/4 and w is this stage's root, DIF performs:
 -- (a+c,b+d,(a-c)*w^j,(b-d)*w^(j+q)), then the two half-size butterflies.
 -- This is the original two-stage computation, including its trivial roots.
 local tableDIF4!(a:NewArray(F),s:Index,n:SNat,rs:Index):()=={
  fourCount ==> (4@SingleInteger pretend SNat);
  size:=n;quarterRoot:=n quo fourCount;
  while size>=fourCount repeat {
   q:=size quo fourCount;half:=q+q;threeQ:=half+q;stride:=n quo size;k:SNat:=0;
   while k<n repeat {
    j:SNat:=0;ti:SNat:=0;
    while j<q repeat {
     i:=at(s,k+j);aa:=elt(a,i);bb:=elt(a,at(i,q));cc:=elt(a,at(i,half));dd:=elt(a,at(i,threeQ));
     u:=aa+cc;v:=aa-cc;h:=bb+dd;t:=(bb-dd)*elt(a,at(rs,ti+quarterRoot));
     if j~=0 then v:=v*elt(a,at(rs,ti));
     first:=u+h;second:=u-h;third:=v+t;fourth:=v-t;
     if j~=0 then {w2:=elt(a,at(rs,ti+ti));second:=second*w2;fourth:=fourth*w2;}
     set!(a,i,first);set!(a,at(i,q),second);set!(a,at(i,half),third);set!(a,at(i,threeQ),fourth);
     j:=j+1;ti:=ti+stride;
    }k:=k+size;
   }size:=q;
  }
  if size=twoCount then {
   k:SNat:=0;while k<n repeat {i:=at(s,k);u:=elt(a,i);v:=elt(a,next i);set!(a,i,u+v);set!(a,next i,u-v);k:=k+twoCount;}
  }
 }
 -- The inverse traversal fuses the corresponding two increasing-size stages.
 -- The existing convolution still supplies inverse normalization/reversal.
 local tableDIT4!(a:NewArray(F),s:Index,n:SNat,rs:Index):()=={
  fourCount ==> (4@SingleInteger pretend SNat);
  size:SNat:=fourCount;completed:SNat:=1;quarterRoot:=n quo fourCount;
  while size<=n repeat {
   q:=size quo fourCount;half:=q+q;threeQ:=half+q;stride:=n quo size;k:SNat:=0;
   while k<n repeat {
    j:SNat:=0;ti:SNat:=0;
    while j<q repeat {
     i:=at(s,k+j);aa:=elt(a,i);bb:=elt(a,at(i,q));cc:=elt(a,at(i,half));dd:=elt(a,at(i,threeQ));
     if j~=0 then {w2:=elt(a,at(rs,ti+ti));bb:=bb*w2;dd:=dd*w2;}
     u:=aa+bb;v:=aa-bb;h:=cc+dd;t:=(cc-dd)*elt(a,at(rs,ti+quarterRoot));
     if j~=0 then h:=h*elt(a,at(rs,ti));
     set!(a,i,u+h);set!(a,at(i,q),v+t);set!(a,at(i,half),u-h);set!(a,at(i,threeQ),v-t);
     j:=j+1;ti:=ti+stride;
    }k:=k+size;
   }
   completed:=size;if size>n quo fourCount then break;size:=size*fourCount;
  }
  -- An odd number of binary stages leaves one final ordinary stage.
  if completed<n then {
   half:=n quo twoCount;j:SNat:=0;
   while j<half repeat {
    i:=at(s,j);u:=elt(a,i);t:=elt(a,at(i,half));
    if j~=0 then t:=t*elt(a,at(rs,j));
    set!(a,i,u+t);set!(a,at(i,half),u-t);j:=j+1;
   }
  }
 }
