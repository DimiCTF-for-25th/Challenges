#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>
#include <time.h>
#include <sys/random.h>
#include <stdint.h>
//gcc prob.c -o prob -m64 -fstack-protector -O0 -no-pie -fcf-protection=none
void initialize(){
    setvbuf(stdin, NULL, _IONBF, 0);
    setvbuf(stdout, NULL, _IONBF, 0);
}

char *pr[] = {"0","red","green","yellow","purple","white","alpha","DIMI","Sunny","house"};

uint32_t randomm(uint32_t range) {
    if (range < 2) return 0;

    uint32_t r;
    uint32_t limit = UINT32_MAX - (UINT32_MAX % range);

    while (1) {
        if (getrandom(&r, sizeof(r), 0) != sizeof(r)) {
            perror("getrandom");
            exit(1);
        }

        if (r < limit)
            return r % range;
    }
}

uint32_t between(uint32_t min, uint32_t max){
    return min + randomm(max - min + 1);
}

int main(){
    int ct = 4;
    char answer[128];
    char your_write[128];

    initialize();

    memset(answer,0,sizeof(answer));
    memset(your_write,0,sizeof(your_write));

    puts("What is your name?");
    read(0, your_write, 0x100);

    printf("Hello %s!\n",your_write);
    puts("Welcome to the Memory game.");
    sleep(2);
    puts("Before we start, let me explain the rules.");
    sleep(2);
    puts("When the game starts, I will show you colors or words one by one.");
    sleep(3);
    puts("You start memorizing the colors or words that appear one by one.");
    sleep(3);
    puts("When asked to write the answer, you can simply write the numbers corresponding to the words or colors in order all at once.");
    sleep(4);
    puts("Here is an example.");
    sleep(2);
    puts("1. red");
    puts("2. green");
    puts("================");
    printf("red");
    fflush(stdout);
    sleep(1);
    
    printf("\r\033[2K");
    printf("green");
    fflush(stdout);
    sleep(1);
    printf("\r\033[2K");
    sleep(2);
    puts("The answer is 12.");
    sleep(4);
    puts("This game has 100 rounds, and clearing them all will display a flag.");
    sleep(4);
    puts("Now..");
    sleep(2);
    puts("Let's start the game");
    sleep(3);
    printf("\033[H\033[J");
    fflush(stdout);
    while (1){
        for (int i = 1; i <= 100; i++){
            useconds_t delay = (useconds_t)(3000000.0 / i);
            printf("Round %d\n",i);
            memset(answer,0,sizeof(answer));
            memset(your_write,0,sizeof(your_write));
            puts("1. red");
            puts("2. green");
            puts("3. yellow");
            puts("4. purple");
            if (i >= 20){
                ct = 6;
                puts("5. white");
                puts("6. alpha");
            }
            if (i >= 50){
                ct = 8;
                puts("7. DIMI");
                puts("8. Sunny");
            }
            if (i >= 80){
                ct = 9;
                puts("9. house");
            }
            puts("==================");
            for (int j = 1; j <= i; j++){
                int r = between(1,ct);
                answer[j-1] = '0' + r;
                printf("%s",pr[r]);
                fflush(stdout);
                usleep(delay);
                printf("\r\033[2K");
                usleep(100000);
            }
            answer[i] = '\n';
            printf("> ");
            read(0, your_write, 0x100);
            if (strcmp(answer, your_write) == 0){
                puts("Correct!");
                sleep(1);
                printf("\033[H\033[J");
                fflush(stdout);
                if (i == 100){
                    FILE *fp = fopen("flag", 1);

                    if(fp == NULL){
                        perror("there is no flag file");
                        return 1;
                    }

                    while (fgets(your_write, sizeof(your_write), fp) != NULL){
                        fputs(your_write, stdout);
                    }
                    fclose(fp);
                    exit(-1);
                }
            }
            else{
                memset(your_write,0,sizeof(your_write));
                break;
            }
        }
        puts("play again?");
        read(0, your_write, 1);
        while (getchar() != '\n');
        if (your_write[0] != 'y'){
            break;
        }
        printf("\033[H\033[J");
        fflush(stdout);
    }
    return 0;
}