#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>

//gcc prob.c -o prob -fno-stack-protector -no-pie

void Init() {
    setbuf(stdin, 0);
    setbuf(stdout, 0);
    setbuf(stderr, 0);
}

void win(){
    char *argv[] = {"/bin/sh", NULL};
    char *envp[] = {NULL};

    execve("/bin/sh", argv, envp);
}

int main(){
    char recipe[16];

    Init();
    memset(recipe, 0, sizeof(recipe));

    puts("I want to eat a Pancake with butter, Please tell me the recipe");

    gets(recipe);

    if (strlen(recipe) > 20){
        puts("I can't remember sorry T.T");
        exit(-1);
    }

    puts("Thanks!!");

    return 0;
}