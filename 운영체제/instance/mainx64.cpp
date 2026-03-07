/*

이해를 돕기 위한 .cpp 파일입니다.

iso/kernel_x64.elf 의 원본 소스코드 중 하나입니다.

*/
#include <MYOS64>
#include "io.hpp"
#define FLAG_LEN 17

using namespace myos;

DEFAULTx64(); // x64 시스템으로 진입하게 위한 매크로입니다.

int *flag_number = (int *)80_MB; // 80 MB 주소를 가리키는 포인터입니다.

PML4<PagingSize::_4KB, 100_MB / 4_KB> pml4;
// PML4 페이징 테이블입니다. 4KB 블록 단위로, 100 MB 를 매핑합니다.

Random random; // 랜덤을 위한 객체입니다.

int shuffle_block[FLAG_LEN] = {
    0,
};
int checked[FLAG_LEN] = {
    0,
};

/*

FLAG 길이는 17 이고, 플래그는 DIM!{...} 형태입니다.

ex) DIM!{1234567890q}

플래그의 문자들은 DIM!{} 를 포함해서 전부 다 다릅니다.

*/

console::color col[301] = {console::color::red, console::color::blue};

// 색깔을 나타냅니다.

void shuffle(int *shuffled)
{

   for (int i = 0; i < FLAG_LEN; i++)
   {
      int poped = random.randInt(0, FLAG_LEN);
      while (checked[poped])
         poped = random.randInt(0, FLAG_LEN);

      checked[poped] = true;
      shuffled[i] = poped;
   }
}

/*

shuffled 배열에 0 ~ 16 까지의 수들을 넣고 섞어줍니다.

random.shuffle([0, 1, .... , 16]) 과 같은 역할을 합니다.

*/

char flags[7][FLAG_LEN + 1] = {
    "",
    "DIM!{1234567890q}",
    "DIM!{dfghjklzxcv}",
    "DIM!{qwertyuiopa}",
    "DIM!{567890qwert}",
    "DIM!{zxcvbnmlkjh}",
    "DIM!{asdfghjklqw}"};

/*

로컬파일에서 제공되는 플래그는 가짜입니다.

실제 플래그는 remote 로 따야합니다.

*/

void fault()
{

   serial::write(
       "A problem has been detected and OS has been shut down to prevent damage to your computer.\n\n");
   serial::write("The problem seems to be caused by the following behavior : ???\n\n");
   serial::write("But if you want to get flag, you don\'t have to face this screen.\n");
   serial::write("Please restart computer from hardware.\n\n");
   serial::write("** System halted **\n");

   while (true)
      asm("hlt");
}

/*

asm ("hlt"); 는 CPU 를 멈추게 하는 명령어입니다.

while (true); 와 거의 비슷합니다.

*/

void Main(void *prms)
{

   asm("cli");

   for (char *i = (char *)(90_MB - 500_KB); (int)i < 90_MB + 500_KB; i++)
   {
      int randnum = random.randInt(0, 36);
      char ch = '\0';
      if (randnum < 10)
         ch = randnum + '0';
      else
         ch = randnum - 10 + 'a';

      *i = ch;
   }
   // 90 MB - 500 KB 부터 90 MB + 500 KB 까지의 주소에 랜덤한 문자들을 채워넣습니다.

   if (*flag_number == 0)
      *flag_number = random.randInt(1, 7);
   // *flag_number 이 0 이면, 1 ~ 6 사이의 랜덤한 수를 flag_number 에 넣습니다.

   char *flag = flags[*flag_number];
   // 이 *flag 가 remote 에선 실제 플래그 6개중 하나입니다.
   // 6개의 플래그중 하나만 입력하여도 정답입니다.

   int shuffle_more = random.randInt(0, FLAG_LEN) - (FLAG_LEN >> 1);
   shuffle(shuffle_block);

   // shuffle_more 는 -8 ~ 8 사이의 랜덤한 수입니다.
   // shuffle_block 배열에 0 ~ 16 까지의 수들이 섞여서 들어갑니다.

   for (int i = 0; i < FLAG_LEN; i++)
      shuffle_block[i] += shuffle_more;
   /*

   shuffle_block 배열의 모든 원소에 shuffle_more 를 더해줍니다.
   그럼 0 + shuffle_more ~ 16 + shuffle_more 사이의 수들이 섞여있게 됩니다.


   ex)

      shuffle_more 이 3이라고 하면, shuffle_block 은 다음과 같습니다,

      { 10, 14, 3, 6, 16, 17, 8, 7, 13, 4, 9, 11, 19, 15, 12, 5, 18 }


   ex2)

      shuffle_more 이 -8 이면 다음과 같이 됩니다.

      { 6, -7, 3, -8, 4, 7, 8, -2, -3, -5, -4, -1, 2, 1, 0, -6, 5 }

   */

   for (int i = 0; i < FLAG_LEN; i++)
   {
      char *block = (char *)(90_MB + (i * (int)(4_KB)));
      *block = flag[i];
   }

   /*

   flag 의 17개 문자들을 한 글자씩 90 MB 부터 90 MB + 16 * 4 KB 까지의 주소에 넣습니다.

   현재 PML4 테이블은 가상주소와 물리주소가 일치합니다. (identity mapping)

   64비트에서는 항상 가상주소를 통해 물리주소를 접근한다는 것을 명심하세요.

   ex)

      flag 가 DIM!{1234567890q} 라면,

      90 MB 주소에는 'D' 가, 90 MB + 4 KB 주소에는 'I', ... , 90 MB + 16 * 4 KB 주소에는 'q' 가 들어갑니다.

      90 MB + 4 KB * i 주소에는 flag[i] 가 들어갑니다.
   */

   for (int i = 0; i < FLAG_LEN; i++)
   {
      pml4[90_MB / 4_KB + i].map(90_MB / 4_KB + shuffle_block[i]);
   }

   /*

   결전의 순간입니다.

   PML4 테이블의 90 MB / 4 KB + i 번째 엔트리에, 90 MB / 4 KB + shuffle_block[i] 번째 페이지를 매핑합니다.

   ex)

      shuffle_block[0] 이 10 이면, PML4 테이블의 90 MB / 4 KB + 0 번째 엔트리에 90 MB / 4 KB + 10 번째 페이지를 매핑합니다.

      shuffle_block[1] 이 14 라면, PML4 테이블의 90 MB / 4 KB + 1 번째 엔트리에 90 MB / 4 KB + 14 번째 페이지를 매핑합니다.

      ...

      shuffle_block[16] 이 18 이면, PML4 테이블의 90 MB / 4 KB + 16 번째 엔트리에 90 MB / 4 KB + 18 번째 페이지를 매핑합니다.

   90 MB / 4 KB + shuffle_block[i] 번째 페이지에는 flag[i] 가 들어있습니다.

   */

   pml4.load(); // PML4 테이블을 CPU 에 로드하면 바로 매핑이 적용됩니다.

   serial::write("\n\n\n");

   bool option4_able = true; // 별 상관없는 변수입니다, 저도 이걸 왜 넣었는지 모르겠습니다.

   while (true)
   {
      serial::write("What you can do : \n\n");

      serial::write(" 1. Face a death screen\n");
      serial::write(" 2. Read char from Address\n");
      serial::write(" 3. Calculate number\n\n");

      char buf[100] = {
          0,
      };

      serial::read(buf, 40);

      int choice = buf[0] - '0';

      serial::write("\n\n");

      /*

      1을 입력하면 fault() 함수를 실행해서 컴퓨터를 멈추게 합니다.

      2를 입력하면 주소를 입력받아서, 그 주소에 있는 문자를 출력합니다. 단, 85 MB ~ 95 MB 사이의 주소만 입력받습니다.

      3을 입력하면 간단한 계산기를 실행합니다. 곱셈과 나눗셈이 가능합니다. 나눗셈에서 0으로 나누는 경우는 예외처리합니다.

      연산에서 입력되는 수가 오버플로우 될 경우는 오버플로우 된 대로 입력받습니다.

      */

      switch (choice)
      {
      case 1:
         fault();

         break;
      case 2:
      {
         serial::write("Type address to read (decimal) : ");
         char buf[50] = {
             0,
         };

         serial::read(buf, 10);

         uint64 address = strToInt(buf);

         if (85_MB <= address && address <= 95_MB)
            serial::putchar(*(char *)address);
         else
            serial::write("Write address between 85MB to 95MB...");

         // 주소는 10진수로 입력받습니다.
      }
      break;
      case 3:
      {

         serial::write("calculate:\n");
         serial::write(" 1. multiple\n");
         serial::write(" 2. divide\n\n");

         char buf[50] = {
             0,
         };

         serial::read(buf, 10);

         int choice = strToInt(buf);

         int a = 0;
         int b = 0;

         serial::read(buf, 12);
         a = strToInt(buf);

         for (int i = 0; i < 50; i++)
            buf[i] = 0;

         serial::read(buf, 12);
         b = strToInt(buf);

         if (choice == 1)
         {
            char buf2[50] = {
                0,
            };
            intToStr((int64)(a * b), buf2);
            serial::write(buf2);
         }

         else if (choice == 2)
         {
            if (b == 0)
               serial::write("don\'t divide with zero...\n");
            else
            {
               char buf2[50] = {
                   0,
               };
               int c = a / b;

               intToStr((int64)c, buf2);
               serial::write(buf2);
            }
         }
      }
      break;
      }

      serial::write("\n\n");
   }
}