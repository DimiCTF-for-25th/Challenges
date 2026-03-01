#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>
#include <inttypes.h>

//gcc prob.c -o prob -O0 -fstack-protector -no-pie -fno-pie -Wl,-z,relro -Wl,-z,noexecstack -fcf-protection=none

static int check = 0;

void Init() {
    setbuf(stdin, 0);
    setbuf(stdout, 0);
    setbuf(stderr, 0);
}

static uint64_t read_u64(void) {
    char buf[64];
    if (!fgets(buf, sizeof(buf), stdin)) exit(1);
    return strtoull(buf, NULL, 0);
}

int main(){
    char buf[64];
    
    Init();
    memset(buf, 0, sizeof(buf));
    if (check == 0){
        puts("Last chance!!");
        uint64_t val = read_u64();
        uint64_t addr = read_u64();

        *(uint64_t*)addr = val;
        check = 1;
    }
    read(0, buf, 128);
    printf("%s",buf);
    return 0;
}