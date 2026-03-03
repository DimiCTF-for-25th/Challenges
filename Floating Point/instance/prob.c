#include <stdio.h>

void win() {
    char flag[256];
    FILE *fp = fopen("./flag","r");
    if (!fp) {
        puts("error");
        return;
    }
    fgets(flag, 256, fp);
    puts(flag);
    fclose(fp);
}

int main(void) {
    float a, b;
    scanf("%f %f", &a, &b);
    
    a *= a, b *= b;
    if (a >= 0 || !b || b + b != b) return 0;
    
    win();
    return 0;
}