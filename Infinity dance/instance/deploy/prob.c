#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>
#include <inttypes.h>
#include <stddef.h>
#include <linux/seccomp.h>
#include <linux/filter.h>
#include <linux/audit.h>
#include <sys/prctl.h>
#include <sys/syscall.h>

// gcc prob.c -o prob -Os -fstack-protector-all -no-pie -fno-pie \
//   -Wl,-z,norelro -Wl,-z,noexecstack -Wl,-T,order.ld \
//   -falign-functions=1 -fno-inline -s

long long input(void);
void init_seccomp(void);
void secret_body(void);

__attribute__((section(".text.secret"), naked, used))
void secret(void){
    __asm__ volatile(
        "jmp secret_body\n"
    );
}

__attribute__((section(".text.main"), noinline, used))
int main(void){
    char val;
    uint64_t addr = 0;

    setbuf(stdin, 0);
    setbuf(stdout, 0);
    setbuf(stderr, 0);

    init_seccomp();

    val = (char)input();
    addr = (uint64_t)input();
    *(char *)addr = val;

    return 0;
}

__attribute__((section(".text.after_main"), noinline, used, destructor(65535)))
static void my_fini(void){
    asm volatile("" ::: "memory");
}

__attribute__((section(".text.zzz"), noinline, used))
void secret_body(void){
    puts("go away");
    sleep(1);
}

__attribute__((section(".text.zzz"), noinline, used))
long long input(void){
    long long result = 0;
    char c;

    while (1){
        c = getchar();
        if (c == '\n')
            break;

        result = result * 10 + (c - '0');
    }
    return result;
}

__attribute__((section(".text.zzz"), noinline, used))
void init_seccomp(void){
    struct sock_filter filter[] = {
        BPF_STMT(BPF_LD  | BPF_W | BPF_ABS, offsetof(struct seccomp_data, arch)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, AUDIT_ARCH_X86_64, 0, 5),

        BPF_STMT(BPF_LD  | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, __NR_execve,   2, 0),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, __NR_execveat, 1, 0),

        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_KILL_PROCESS),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_KILL_PROCESS),
    };

    struct sock_fprog prog = {
        .len = (unsigned short)(sizeof(filter) / sizeof(filter[0])),
        .filter = filter,
    };

    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) == -1){
        perror("prctl(NO_NEW_PRIVS)");
        exit(1);
    }

    if (prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &prog) == -1){
        perror("prctl(SECCOMP)");
        exit(1);
    }
}