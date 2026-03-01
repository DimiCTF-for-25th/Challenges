#include <stdio.h>
#include <stdlib.h>

void initialize() {
    setvbuf(stdin, NULL, _IONBF, 0);
    setvbuf(stdout, NULL, _IONBF, 0);
}

int main(){
    char command[16];
    char buf[100];

    initialize();

    printf("Input: ");
    scanf("%15s",command);

    snprintf(buf, sizeof(buf), "echo %s", command);
    system(buf);
    return 0;
}