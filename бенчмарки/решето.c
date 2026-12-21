#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
int main(){ int64_t n=20000000; int64_t*f=malloc((n+1)*8); for(int64_t i=0;i<=n;i++)f[i]=1; f[0]=f[1]=0;
 for(int64_t p=2;p*p<=n;p++) if(f[p]) for(int64_t m=p*p;m<=n;m+=p) f[m]=0;
 int64_t c=0; for(int64_t i=0;i<=n;i++) c+=f[i]==1; printf("%lld\n",(long long)c); return 0; }
