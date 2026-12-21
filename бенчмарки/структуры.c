#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
typedef struct{int64_t x,y;}P;
int main(){ int64_t n=3000000; P**a=malloc(n*sizeof(P*)); for(int64_t i=0;i<n;i++){a[i]=malloc(sizeof(P));a[i]->x=i;a[i]->y=i*2;}
 int64_t s=0; for(int64_t i=0;i<n;i++) s=(s+a[i]->x+a[i]->y)%1000003; printf("%lld\n",(long long)s); return 0; }
