/* حسابات رياضية في دالة: جذر تربيعي بطريقة نيوتن، 25000 مرة */
#include <stdio.h>
#include <math.h>

static double root_of(double value) {
  double guess = value / 2;
  double step = 0;
  while (step < 20) {
    guess = (guess + value / guess) / 2;
    step += 1;
  }
  return guess;
}

int main(void) {
  double total = 0;
  double counter = 1;
  while (counter <= 25000) {
    total += root_of(counter * 1.0);
    counter += 1;
  }
  printf("%.0f\n", floor(total + 0.5));
  return 0;
}
