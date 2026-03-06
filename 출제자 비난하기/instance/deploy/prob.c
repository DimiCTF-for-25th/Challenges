#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

void Init() {
    setbuf(stdin, 0);
    setbuf(stdout, 0);
    setbuf(stderr, 0);
}

void binan(int *score){
    puts("Good job!!\n");
    *score += 1;
    return;
}

void chingchan(int *score){
    puts("you're bad!!\n");
    *score -= 1000000;
    return;
}

int main(){
    int score = 0;
    int choose = 0;
    int check = 0;
    int c;
    Init();

    puts("Catch the flag by binaning Cmon and Lyla4 200 million times!!\n");

    while (check == 0){
        puts("=====================");
        puts("1. binan hagi");
        puts("2. chingchan hagi");
        puts("=====================");
        printf("Now score : %d\n",score);
        printf("> ");

        if(scanf("%d", &choose) != 1){
            while((c = getchar()) != '\n' && c != EOF){
                continue;
            }
        }

        switch (choose){
            case 1:
                binan(&score);
                break;
            case 2:
                chingchan(&score);
                break;
            default:
                puts("just binan okay?\n");
                break;
        }
        if (score == 199999999){
            puts("binan is bad!!");
            exit(0);
        }
        else if (score >= 200000000){
            puts("Congratulations!");
            check = 1;
        }
        choose = 0;
    }

    FILE *fp = fopen("flag", "r");

    if(fp == NULL){
        perror("there is no flag file");
        return 1;
    }

    char buf[512];
    while (fgets(buf, sizeof(buf), fp) != NULL){
        fputs(buf, stdout);
    }
    fclose(fp);

    return 0;
}
