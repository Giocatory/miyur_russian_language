#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
static int64_t add(int64_t a,int64_t b){int64_t r; if(__builtin_add_overflow(a,b,&r)) abort(); return r;}
static int64_t sub(int64_t a,int64_t b){int64_t r; if(__builtin_sub_overflow(a,b,&r)) abort(); return r;}
static int64_t fib(int64_t n){ return n<2?n:add(fib(sub(n,1)),fib(sub(n,2))); }
int main(){ printf("%lld\n",(long long)fib(38)); return 0; }
