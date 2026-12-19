/* ترتيب قائمة: 100000 رقم مولّد بمعادلة ثابتة، وبعدين ترتيب */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>

static int cmp_double(const void* pa, const void* pb) {
  double a = *(const double*)pa;
  double b = *(const double*)pb;
  if (a < b) return -1;
  if (a > b) return 1;
  return 0;
}

int main(void) {
  int n = 100000;
  double* numbers = malloc(sizeof(double) * (size_t)n);
  if (!numbers) return 1;
  double seed = 12345;
  int i = 0;
  while (i < n) {
    seed = fmod(seed * 48271, 2147483647);
    numbers[i] = seed;
    i++;
  }
  qsort(numbers, (size_t)n, sizeof(double), cmp_double);
  printf("%d\n", n);
  printf("%.0f\n", numbers[0]);
  printf("%.0f\n", numbers[n - 1]);
  free(numbers);
  return 0;
}
