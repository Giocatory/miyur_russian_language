#include <stdio.h>
#include <stdint.h>
int main(){ int64_t s=0,i=0; while(i<400000000){ s=(s+(i*3)%7)%1000003; i++; } printf("%lld\n",(long long)s); return 0; }
