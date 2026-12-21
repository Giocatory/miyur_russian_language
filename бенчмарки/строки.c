#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
int main(){ int64_t n=1000000; char**p=malloc(n*sizeof(char*)); size_t tot=0;
 for(int64_t i=0;i<n;i++){ char b[32]; int l=snprintf(b,32,"п%lld",(long long)i); p[i]=strdup(b); tot+=l; }
 tot+=n-1; char*all=malloc(tot+1); size_t o=0; for(int64_t i=0;i<n;i++){ size_t l=strlen(p[i]); memcpy(all+o,p[i],l); o+=l; if(i<n-1) all[o++]=','; } all[o]=0;
 int64_t c=0; for(size_t i=0;i<o;i++) if(all[i]==',') c++; printf("%lld\n%lld\n",(long long)o,(long long)c); return 0; }
