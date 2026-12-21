#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
static int64_t add(int64_t a,int64_t b){int64_t r; if(__builtin_add_overflow(a,b,&r)) abort(); return r;}
static int64_t mul(int64_t a,int64_t b){int64_t r; if(__builtin_mul_overflow(a,b,&r)) abort(); return r;}
static int64_t rem(int64_t a,int64_t b){ if(b==0||(a==INT64_MIN&&b==-1)) abort(); return a%b; }
int main(){ int64_t s=0,i=0; while(i<400000000){ s=rem(add(s,rem(mul(i,3),7)),1000003); i=add(i,1);} printf("%lld\n",(long long)s); return 0; }
