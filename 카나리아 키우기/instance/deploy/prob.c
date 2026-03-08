#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>

//gcc prob.c -o prob -m64 -fstack-protector -O0 -no-pie -fcf-protection=none

void initialize() {
    setvbuf(stdin, NULL, _IONBF, 0);
    setvbuf(stdout, NULL, _IONBF, 0);
}

void win(){
    char *argv[] = {"/bin/sh", NULL};
    char *envp[] = {NULL};

    execve("/bin/sh", argv, envp);
}

int main(void) {
    int buf[2] = {0};

    initialize();
    for (int i = 0; i <= 7; i++) {
        scanf("%d", &buf[i]);
    }

    return 0;
}