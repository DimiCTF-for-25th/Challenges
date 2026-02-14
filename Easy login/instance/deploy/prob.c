#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>

//gcc chall.c -o chall -no-pie

char user_id[16] = "freshman";
char password[8] = "DIMICTF";

void Init() {
    setbuf(stdin, 0);
    setbuf(stdout, 0);
    setbuf(stderr, 0);
}

void win(){
    system("/bin/sh");
}

int main(){
    char buf[8];
    int choose = 0;

    Init();
    while (1){
        choose = 0;
        memset(buf, 0, sizeof(buf));
        printf("password?\n");
        scanf("%7s",buf);

        if (strcmp(buf,password) != 0){
            printf("Password is incorrect");
            exit(-1);
        }
        printf("Welcome, %s\n",user_id);

        if (strcmp(user_id,"admin") == 0){
            win();
        }
        while (choose != -99){
            memset(buf, 0, sizeof(buf));
            printf("1. change the password\n");
            printf("2. change the id\n");
            printf("3. write a note\n");
            printf("4. logout\n");
            printf("> ");
            scanf("%d",&choose);

            switch (choose){
                case 1:
                    printf("write a index : ");
                    scanf("%d",&choose);
                    
                    if (choose > 7){
                        printf("index is too big\n");
                        break;
                    }
                    
                    printf("new password : ");
                    scanf(" %c", &password[choose]);
                    choose = 0;
                    break;
                case 2:
                    printf("write a new id : ");
                    scanf("%7s",buf);
                    if (strcmp(buf,"admin") == 0){
                        printf("Banned ID\n");
                        break;
                    }

                    strcpy(user_id,buf);
                    break;
                case 3:
                    printf("write a note : ");
                    scanf("%7s",buf);
                    break;
                case 4:
                    choose = -99;
                    break;
                default:
                    printf("Write a correct number\n");
                
            }
        }
    }
    return 0;
}