#include <MYOS64>
#include "io.hpp"
#define FLAG_LEN 17

using namespace myos;

DEFAULTx64();

int* flag_number = (int*)80_MB;

PML4<PagingSize::_4KB, 100_MB / 4_KB> pml4;
Random random;

int shuffle_block[FLAG_LEN] = { 0, };
int checked[FLAG_LEN] = { 0, };
console::color col[301] = { console::color::red, console::color::blue };


void shuffle(int* shuffled) {

   for (int i = 0; i < FLAG_LEN; i++) {
      int poped = random.randInt(0, FLAG_LEN);
      while (checked[poped]) poped = random.randInt(0, FLAG_LEN);

      checked[poped] = true;
      shuffled[i] = poped;
   }
}

char flags[7][FLAG_LEN + 1] = {
   "",
   "DIM!{1234567890q}",
   "DIM!{dfghjklzxcv}",
   "DIM!{qwertyuiopa}",
   "DIM!{567890qwert}",
   "DIM!{zxcvbnmlkjh}",
   "DIM!{asdfghjklqw}"
};

// 플래그의 글자는 모두 다르다.
// 로컬에서는 가짜 플래그이다.
// 실제 플래그는 서버로 따야한다.

void fault() {

   serial::write(
      "A problem has been detected and OS has been shut down to prevent damage to your computer.\n\n"
   );
   serial::write("The problem seems to be caused by the following behavior : ???\n\n");
   serial::write("But if you want to get flag, you don\'t have to face this screen.\n");
   serial::write("Please restart computer from hardware.\n\n");
   serial::write("** System halted **\n");

   while (true) asm("hlt");
}

void Main(void* prms) {

   asm("cli");

   for (char* i = (char*)(90_MB - 500_KB); (int)i < 90_MB + 500_KB; i++) {
      int randnum = random.randInt(0, 36);
      char ch = '\0';
      if (randnum < 10) ch = randnum + '0';
      else ch = randnum - 10 + 'a';
      
      *i = ch;
   }

   if (*flag_number == 0) *flag_number = random.randInt(1, 7);

   char* flag = flags[*flag_number];
   int shuffle_more = random.randInt(0, FLAG_LEN) - (FLAG_LEN >> 1);

   shuffle(shuffle_block);

   for (int i = 0; i < FLAG_LEN; i++) shuffle_block[i] += shuffle_more;

   for (int i = 0; i < FLAG_LEN; i++) {
      char* block = (char*)(90_MB + (i * (int)(4_KB)));
      *block = flag[i];
   }

   for (int i = 0; i < FLAG_LEN; i++) {
      pml4[90_MB / 4_KB + i].map(90_MB / 4_KB + shuffle_block[i]);

   }

   pml4.load();

   serial::write("\n\n\n");

   bool option4_able = true;

   while(true) {
      serial::write("What you can do : \n\n");

      serial::write(" 1. Face a death screen\n");
      serial::write(" 2. Read char from Address\n");
      serial::write(" 3. Calculate number\n\n");

      char buf[100] = { 0, };
      
      serial::read(buf, 40);

      int choice = buf[0] - '0';

      serial::write("\n\n");

      switch (choice) {
      case 1:
         fault();

         break;
      case 2: {
         serial::write("Type address to read (decimal) : ");
         char buf[50] = { 0, };
         
         serial::read(buf, 10);

         uint64 address = strToInt(buf);

         if (85_MB <= address && address <= 95_MB) serial::putchar(*(char*)address);
         else serial::write("Write address between 85MB to 95MB...");

      }
         break;
      case 3: {

         serial::write("calculate:\n");
         serial::write(" 1. multiple\n");
         serial::write(" 2. divide\n\n");

         char buf[50] = { 0, };

         serial::read(buf, 10);

         int choice = strToInt(buf);

         int a = 0;
         int b = 0;

         serial::read(buf, 12);
         a = strToInt(buf);

         for (int i = 0; i < 50; i++) buf[i] = 0;

         serial::read(buf, 12);
         b = strToInt(buf);

         if (choice == 1) {
            char buf2[50] = { 0, };
            intToStr((int64)(a * b), buf2);
            serial::write(buf2);
         }

         else if (choice == 2) {
            if (b == 0) serial::write("don\'t divide with zero...\n");
            else {
               char buf2[50] = { 0, };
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
