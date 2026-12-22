---- coefficient-laws.as: Named builder contracts and nested immutable values.
#include "aldormath"
#library PolynomialTypes "polynomial-type.ao"
#library PolynomialValues "univariate-values.ao"
#library BuilderClients "builder-clients.ao"
import from PolynomialTypes,PolynomialValues,BuilderClients,Integer,Natural,SingleInteger;
checks:SingleInteger:=0;
verify(ok:Bool):()=={
    free checks;
    if not ok then error "Named polynomial builder mismatch";
    checks:=checks+1;
}

checkDense():()=={
    P==UnivariatePolynomial Integer;B==Builder$P;
    import from P,B;
    verify(B has UnivariatePolynomialBuilderType(Integer,P));
    p:P:=monom(3,4);
    b:B:=new(p)$B;
    (published,reused):=publishThenReuse!(b,2,7)$DenseCoefficientClient(Integer,P,B);
    verify(published=monom(3,4)+monom(7,2));
    verify(reused=monom(7,2));verify(build! b=0);
    verify(p=monom(3,4));
}
checkSparse():()=={
    P==SparseUnivariatePolynomial(Integer,Natural);B==Builder$P;
    import from P,B;
    verify(B has SparseUnivariatePolynomialBuilderType(Integer,Natural,P));
    big:Natural:=99999999999999999999999999999999999999999;
    p:P:=monom(3,big);
    b:B:=new(p)$B;
    (published,reused):=publishThenReuse!(b,2,7)$SparseCoefficientClient(Integer,Natural,P,B);
    verify(published=monom(3,big)+monom(7,2));
    verify(reused=monom(7,2));verify(build! b=0);
    verify(p=monom(3,big));
}
checkNested():()=={
    R==UnivariatePolynomial Integer;BR==Builder$R;
    P==UnivariatePolynomial R;B==Builder$P;
    import from R,BR,P,B;
    c:R:=monom(5@Integer,1@Natural)$R;
    inner:BR:=new(c)$BR;
    outer:B:=new()$B;
    setCoeff!(outer,2@Natural,c);
    published:P:=build! outer;
    setCoeff!(inner,1@Natural,7@Integer);
    changed:R:=build! inner;
    verify(coeff(c,1)=5@Integer);
    verify(coeff(coeff(published,2),1)=5@Integer);
    setCoeff!(outer,2@Natural,changed);
    reused:P:=build! outer;
    verify(coeff(coeff(reused,2),1)=7@Integer);
    verify(coeff(coeff(published,2),1)=5@Integer);
    verify(build! outer=0@P);verify(build! inner=0@R);
}
checkDense();checkSparse();checkNested();
print<<"Named builders PASS="<<checks<<" FAIL=0 SKIP=0"<<newline;
