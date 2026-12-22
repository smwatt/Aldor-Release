// Matched mathematical-domain reference for L1.7a, following InPlaceFFT in
// ntt_constexpr_zmod.cpp and the archived multiply.h. The supplied file is intact.
#include <cstddef>
#include <cstdint>
using U=std::uint64_t;using Wide=__uint128_t;
template<U P> class Montgomery {
 U value_;
 static constexpr U inverseConstant(){U v=1;for(int i=0;i<6;++i)v*=2-P*v;return U(0)-v;}
 static constexpr U reduce(U a,U b){Wide t=Wide(a)*b;U lo=U(t),hi=U(t>>64),m=lo*inverseConstant(),mh=U((Wide(m)*P)>>64);U s=hi+mh;bool carry=s<hi;U u=s+(lo!=0);carry=carry||u<s;if(carry||u>=P)u-=P;return u;}
 public:
 static constexpr Montgomery unchecked(U x){Montgomery v;v.value_=x;return v;}
 static constexpr Montgomery encode(U x){constexpr U r=U((Wide(1)<<64)%P);constexpr U r2=U(Wide(r)*r%P);return unchecked(reduce(x%P,r2));}
 constexpr U raw()const{return value_;}
 constexpr U decode()const{return reduce(value_,1);}
 constexpr Montgomery operator+(Montgomery b)const{U s=value_+b.value_;if(s<value_||s>=P)s-=P;return unchecked(s);}
 constexpr Montgomery operator-(Montgomery b)const{return unchecked(value_>=b.value_?value_-b.value_:P-(b.value_-value_));}
 constexpr Montgomery operator*(Montgomery b)const{return unchecked(reduce(value_,b.value_));}
 constexpr Montgomery pow(U e)const{Montgomery a=*this,r=encode(1);while(e){if(e&1)r=r*a;e>>=1;if(e)a=a*a;}return r;}
};
static constexpr U prime=UINT64_C(15564440312192434177),root=UINT64_C(7450580596923828125);
using F=Montgomery<prime>;
static_assert(sizeof(F)==sizeof(U));
// One length-header word and ordinary 8-byte element slots, matching Gar.
template<class Field> class WordArray {
 U *words_;std::size_t first_;
 public:WordArray(U *words,std::size_t first):words_(words),first_(first){}
 Field get(std::size_t i)const{return Field::unchecked(words_[1+first_+i]);}
 void set(std::size_t i,Field x){words_[1+first_+i]=x.raw();}
};
template<class Array,class Field> static void stage2(Array x,U n,U size,Field step){
 U half=size/2;for(U k=0;k<n;k+=size){Field twiddle=Field::encode(1);for(U j=0;j<half;++j){if(j)twiddle=twiddle*step;Field u=x.get(k+j),t=twiddle*x.get(k+j+half);x.set(k+j,u+t);x.set(k+j+half,u-t);}}
}
template<class Array> static void reverse(Array x,U n){U j=0;for(U i=1;i<n;++i){U bit=n/2;while(j>=bit){j-=bit;bit/=2;}j+=bit;if(i<j){auto a=x.get(i);x.set(i,x.get(j));x.set(j,a);}}}
template<class Array,class Field> static void fft2(Array x,U n,bool inverse){
 U levels=0;for(U m=n;m>1;m/=2)++levels;reverse(x,n);if(!levels)return;
 Field finalRoot=Field::encode(root);if(inverse)finalRoot=finalRoot.pow(prime-2);for(U k=levels;k<59;++k)finalRoot=finalRoot*finalRoot;
 U size=2;for(U level=1;level<=levels;++level){Field step=Field::encode(1);if(level>1){step=finalRoot;for(U k=0;k<levels-level;++k)step=step*step;}stage2(x,n,size,step);if(level<levels)size+=size;}
 if(inverse){Field scale=Field::encode((prime+1)/2).pow(levels);for(U i=0;i<n;++i)x.set(i,x.get(i)*scale);}
}
extern "C" U cppMontEncode(U x){return F::encode(x).raw();}
extern "C" void cppMontStage(U *words,U first,U n,U size,U step){stage2(WordArray<F>(words,first),n,size,F::encode(step));}
extern "C" void cppMontFFT(U *words,U first,U n,U inverse){fft2<WordArray<F>,F>(WordArray<F>(words,first),n,inverse!=0);}
// Caller-owned table variant: no allocation, no representation exposure in loops.
extern "C" void cppMontTableInit(U *words,U first,U n){
 WordArray<F> x(words,first+n);U levels=0;for(U m=n;m>1;m/=2)++levels;F step=F::encode(root);for(U i=levels;i<59;++i)step=step*step;F v=F::encode(1);for(U i=0;i<n/2;++i){x.set(i,v);v=v*step;}
}
extern "C" void cppMontTableFFT(U *words,U first,U n,U dit){
 WordArray<F> x(words,first),roots(words,first+n);
 if(!dit){for(U size=n;size>1;size/=2){U half=size/2,stride=n/size;for(U k=0;k<n;k+=size){U ti=0;for(U j=0;j<half;++j,ti+=stride){F u=x.get(k+j),v=x.get(k+j+half),d=u-v;x.set(k+j,u+v);if(j)d=d*roots.get(ti);x.set(k+j+half,d);}}}}
 else{for(U size=2;size<=n;){U half=size/2,stride=n/size;for(U k=0;k<n;k+=size){U ti=0;for(U j=0;j<half;++j,ti+=stride){F u=x.get(k+j),t=x.get(k+j+half);if(j)t=t*roots.get(ti);x.set(k+j,u+t);x.set(k+j+half,u-t);}}if(size==n)break;size+=size;}}
}
