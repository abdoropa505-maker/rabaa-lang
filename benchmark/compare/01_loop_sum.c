/* حلقة كبيرة + جمع: مجموع 1..1500000 */
#include <stdio.h>

int main(void) {
  double total = 0;
  double counter = 1;
  while (counter <= 1500000) {
    total += counter;
    counter += 1;
  }
  printf("%.0f\n", total);
  return 0;
}
