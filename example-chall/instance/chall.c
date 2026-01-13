#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static void win(void) {
    FILE *fp = fopen("/home/ctf/flag.txt", "r");
    char flag[128];

    if (!fp) {
        puts("flag open failed");
        exit(1);
    }

    if (!fgets(flag, sizeof(flag), fp)) {
        puts("flag read failed");
        fclose(fp);
        exit(1);
    }

    fclose(fp);
    puts(flag);
}

int main(void) {
    char buf[64];

    setvbuf(stdout, NULL, _IONBF, 0);
    setvbuf(stdin, NULL, _IONBF, 0);

    puts("tell me something:");

    /* Intentional overflow for the challenge. */
    read(STDIN_FILENO, buf, 200);

    puts("bye");
    return 0;
}
