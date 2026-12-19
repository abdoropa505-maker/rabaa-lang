/* نصوص: بناء 100000 كلمة، تقسيم، عدّ، بحث */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void) {
  int n = 100000;
  char** words = malloc(sizeof(char*) * (size_t)n);
  char buf[32];
  size_t total = 1;
  for (int i = 0; i < n; i++) {
    snprintf(buf, sizeof buf, "word%d", i % 100);
    words[i] = malloc(strlen(buf) + 1);
    strcpy(words[i], buf);
    total += strlen(buf) + 1;
  }
  char* text_all = malloc(total);
  text_all[0] = 0;
  size_t len = 0;
  for (int i = 0; i < n; i++) {
    size_t wl = strlen(words[i]);
    if (i) text_all[len++] = ' ';
    memcpy(text_all + len, words[i], wl);
    len += wl;
  }
  text_all[len] = 0;

  int part_count = 0;
  for (size_t i = 0; i <= len; i++)
    if (i == len || text_all[i] == ' ') part_count++;
  char** parts = malloc(sizeof(char*) * (size_t)part_count);
  int p = 0;
  char* start = text_all;
  for (size_t i = 0; i <= len; i++) {
    if (i == len || text_all[i] == ' ') {
      text_all[i] = 0;
      parts[p++] = start;
      start = text_all + i + 1;
    }
  }

  /* عدّ: قاموس تجزئة زي اللي في اللغات التانية */
  typedef struct Tally { char* word; long count; struct Tally* next; } Tally;
  enum { TALLY_BUCKETS = 512 };
  Tally* buckets[TALLY_BUCKETS];
  for (int i = 0; i < TALLY_BUCKETS; i++) buckets[i] = 0;
  for (int i = 0; i < part_count; i++) {
    unsigned long h = 5381;
    for (const char* c = parts[i]; *c; c++) h = h * 33 + (unsigned char)*c;
    h %= TALLY_BUCKETS;
    Tally* found = 0;
    for (Tally* e = buckets[h]; e; e = e->next)
      if (strcmp(e->word, parts[i]) == 0) { found = e; break; }
    if (found) found->count++;
    else {
      Tally* e = malloc(sizeof(Tally));
      e->word = parts[i];
      e->count = 1;
      e->next = buckets[h];
      buckets[h] = e;
    }
  }
  long tally_word7 = 0;
  for (int i = 0; i < TALLY_BUCKETS; i++)
    for (Tally* e = buckets[i]; e; e = e->next)
      if (strcmp(e->word, "word7") == 0) tally_word7 = e->count;
  long found99 = 0;
  for (int i = 0; i < part_count; i++)
    if (strcmp(parts[i], "word99") == 0) found99++;

  printf("%d\n", part_count);
  printf("%ld\n", tally_word7);
  printf("%ld\n", found99);

  for (int i = 0; i < n; i++) free(words[i]);
  free(words);
  free(parts);
  free(text_all);
  return 0;
}
