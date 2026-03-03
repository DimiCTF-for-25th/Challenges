#include<stdio.h>
#include<string.h>

int main() {
    char input[100];
    char flag[100];
    memset(input, 0, 100);
    memset(flag, 0, 100);
    FILE *fp = fopen("flag", "r");
    fread(flag, 1, 64, fp);
    fclose(fp);
    puts("Do you know the flag?");
    read(0, input, 200);
    if (strcmp(input, flag)) {
        puts("Wrong!");
    }
    else {
        puts("Correct!");
    }
    return 0;
}