/* قواميس: 100000 إدخال و100000 قراءة */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct Entry { char* key; double value; struct Entry* next; } Entry;

#define BUCKETS 200003

static Entry* table[BUCKETS];
static int entry_count = 0;

static unsigned long hash_key(const char* s) {
  unsigned long h = 5381;
  while (*s) h = h * 33 + (unsigned char)*s++;
  return h % BUCKETS;
}

static void put(const char* key, double value) {
  unsigned long h = hash_key(key);
  for (Entry* e = table[h]; e; e = e->next)
    if (strcmp(e->key, key) == 0) { e->value = value; return; }
  Entry* e = malloc(sizeof(Entry));
  e->key = malloc(strlen(key) + 1);
  strcpy(e->key, key);
  e->value = value;
  e->next = table[h];
  table[h] = e;
  entry_count++;
}

static int get(const char* key, double* out) {
  for (Entry* e = table[hash_key(key)]; e; e = e->next)
    if (strcmp(e->key, key) == 0) { *out = e->value; return 1; }
  return 0;
}

int main(void) {
  char buf[32];
  double counter = 1;
  while (counter <= 100000) {
    snprintf(buf, sizeof buf, "k%.0f", counter);
    put(buf, counter);
    counter += 1;
  }
  double total = 0;
  double probe = 1;
  double value = 0;
  while (probe <= 100000) {
    snprintf(buf, sizeof buf, "k%.0f", probe);
    if (!get(buf, &value)) return 1;
    total += value;
    probe += 1;
  }
  printf("%.0f\n", total);
  printf("%d\n", entry_count);
  return 0;
}
