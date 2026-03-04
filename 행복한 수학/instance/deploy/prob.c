#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>
#include <time.h>
void Init() {
    setbuf(stdin, 0);
    setbuf(stdout, 0);
    setbuf(stderr, 0);
}

void win(){
    system("/bin/sh");
}

int main(){
    int a;
    int b;
    int c;
    int answer = 0;
    int correct = 0;
    srand(time(NULL));
    Init();

    for (int i = 0; i < 3000; i++){
        a = rand() % 1000 + 1;
        b = rand() % 1000 + 1;
        c = rand() % 4 + 1;
        printf("your solve counts : %d\n",correct);
        if (c == 1){
            printf("%d * %d = ?\n",a,b);
            printf("> ");
            scanf("%d",&answer);
            if (answer == a*b){
                puts("Correct!");
                correct++;
            }
            else{
                printf("The answer was %d\n",a*b);
                break;
            }
        }
        else if (c == 2){
            printf("%d / %d = ?\n",a,b);
            printf("> ");
            scanf("%d",&answer);
            if (answer == a/b){
                puts("Correct!");
                correct++;
            }
            else{
                printf("The answer was %d\n",a/b);
                break;
            }
        }
        else if (c == 3){
            printf("%d + %d = ?\n",a,b);
            printf("> ");
            scanf("%d",&answer);
            if (answer == a+b){
                puts("Correct!");
                correct++;
            }
            else{
                printf("The answer was %d\n",a*b);
                break;
            }
        }
        else if (c == 4){
            printf("%d - %d = ?\n",a,b);
            printf("> ");
            scanf("%d",&answer);
            if (answer == a-b){
                puts("Correct!");
                correct++;
            }
            else{
                printf("The answer was %d\n",a*b);
                break;
            }
        }
    }
    if (correct == 3000){
        win();
    }
    else{
        puts("loser~~");
    }
    return 0;
}