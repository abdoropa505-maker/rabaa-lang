# GRAMMAR — the rules Rabaa is built on

**Rabaa (رِباع)** is a programming language whose keywords are English and
whose structure is Arabic nahw (grammar). The whole interpreter is in
`lang.py`. This file documents every grammar rule the interpreter is built on:
its source in Arabic nahw, how it became a language rule, and an example.

Language owner: **Abdelrahman Rabaa**.

---

## Summary table

| # | Grammar rule | Source in nahw | Rule in Rabaa |
|---|---|---|---|
| 1 | Verbal sentence | starts with a verb, then subject, then object | any sentence starting with a verb is verbal: `print x?` |
| 2 | Nominal sentence | topic + predicate, no verb | any sentence starting with a marked name: `x? number` |
| 3 | I'rab | the word's ending marks its role | the markers `!` `?` `:` set type and role |
| 4 | Mabni (built) | its ending never changes | `!` = constant, cannot change |
| 5 | Mu'rab (declined) | its ending changes with position | `?` = mutable variable |
| 6 | Definiteness | the article turns an indefinite into a known noun | `:` = definition (a known function) |
| 7 | Prepositions | the prepositional phrase belongs to the verb and can move | `in` `from` `to` `with` `of` |
| 8 | Conjunctions and negation | و، أو، لا | `and` `or` `not` |
| 9 | Conditional | إن + condition + فـ (linking fa) + answer + إلا | `if` `then` `else` `end` |
| 10 | "For each … do" | "لكل عنصر… افعل" | `each` `in` `do` `end` |
| 11 | Caution / attempt | "حاول… ولو حصل…" | `try` `catch` `end` |

---

## 1. The verbal sentence — verb first

| Item | Detail |
|---|---|
| Nahw source | A verbal sentence starts with a verb, then the subject (فاعل), then the object (مفعول به). In the imperative the subject is a hidden pronoun (أنت). |
| Rule in Rabaa | Any sentence starting with a language verb is verbal. The subject is the hidden pronoun (the programmer), and the object follows. |
| In code | `Parser.parse_verbal()` + `Interp.exec()` |

```
print greeting?          -- print (verb) + greeting? (object); subject hidden
add 7 to total?          -- add (verb) + 7 (object) + to total? (prepositional phrase)
return total? / 4        -- return (verb) + expression (object)
```

Verbs: `print`, `set`, `add`, `put`, `take`, `call`, `return`.
Only `return` takes no object (and it may return without a value, which rule
R3 counts as a violation).

---

## 2. The nominal sentence — topic + predicate, no verb

| Item | Detail |
|---|---|
| Nahw source | A nominal sentence starts with a noun (مبتدأ) completed by a predicate (خبر), with no verb. |
| Rule in Rabaa | Any sentence starting with a marked name is nominal, and it declares that name: its type or its value. |
| In code | `Parser.parse_nominal()` → `Node("Declare")` |

```
counter? number          -- counter (topic) + number (predicate: a type)
greeting? "hello"        -- greeting (topic) + the text (predicate: a value)
pi_value! 3.14159        -- a constant, marker !
sum_two: of left? and right!   -- a function definition: defined name + its predicate (parameters)
```

That is why there is no `var` or `let`: declaration itself is a nominal
sentence.

---

## 3. I'rab — the marker at the end of the name sets its role

The most important decision in the language. In Arabic nahw the word's ending
changes (إعراب) and says what role it plays in the sentence. Here the role is
set by a marker attached to the end of the name, not by its position.

| Marker | Nahw name | Role in Rabaa | Behaviour |
|---|---|---|---|
| `!` | مبني (its ending is fixed) | constant | declared once; any `set` or `add` on it is an error |
| `?` | معرب (its ending changes with position) | mutable variable | its value changes; its type stays fixed |
| `:` | معرَّف (with the definite article) | definition | the name is now a known function, called with `call` |

| Item | Detail |
|---|---|
| Nahw source | I'rab: the ending changes with position. Mabni: the ending never changes. Definiteness: the article makes an indefinite noun known. |
| Rule in Rabaa | A name with no marker is a syntax error. The marker sets the kind (`!`/`?`) and the role (`:`); the parser reads the marker, not the order. |
| In code | `lex()` reads the marker with the name (`Token.marker`); `do_set()` rejects constants |

```
set 42 total?     -- reversed order, still works: the marker says total? is the name
set total? 42     -- exactly the same meaning
print x           -- error: "x" is a name with no i'rab marker
limit! 100
set limit! 50     -- error: a constant (mabni) never changes
```

---

## 4. Prepositions — access and linking

| Word | Origin | Role in Rabaa |
|---|---|---|
| `in` | في | membership and containment: `each x? in list?`, `value? in list?`, `put … in …` |
| `from` | من | source: `take 2 from fruits?`, and ranges: `from 1 to 10` |
| `to` | إلى | destination: `add 5 to total?`, and the end of a range |
| `with` | مع | accompaniment: call arguments `call sum with 3 and 4` |
| `of` | لِ / من | belonging: function parameters `sum: of left? number and right? number` |
| `at` | عند | position or key: `set 5 at 0 in items?`, `insert 7 at 1 in items?` |

| Item | Detail |
|---|---|
| Nahw source | A prepositional phrase belongs to the verb and its position is flexible: it can move forward or back with the same meaning. |
| Rule in Rabaa | A prepositional phrase is identified by its preposition, so its position after the verb does not matter; the parser collects them in a dictionary, not by order. |
| In code | `Parser.parse_tail()` |

```
add 5 to total?      -- object before the prepositional phrase
add to total? 5      -- prepositional phrase before the object; same result
set 5 at 0 in items? -- object (5) + position phrase (at 0) + container phrase (in items?)
```

---

## 5. Conjunctions and negation

| Word | Origin | Role |
|---|---|---|
| `and` | و | joins two conditions `if a? and b? then`, and separates arguments `call f with 1 and 2` |
| `or` | أو | `if a? or b? then` |
| `not` | لا | negation: `if not ready? then` |

Nahw source: conjunctions (و، أو) join two coordinated items; the negation
particle (لا) negates. In code: `parse_and` / `parse_or` / `parse_not`, with
short-circuit evaluation.

---

## 6. The conditional sentence — إن + condition + linking fa + answer + إلا

| Item | Detail |
|---|---|
| Nahw source | The conditional construction: the conditional particle (إن) + the condition verb + the answer, often joined by the فاء. وإلا is its opposite. |
| Rule in Rabaa | `if` (إن) + condition + `then` (the linking fa) + answer, then `elif` (or `else if`) + condition + answer… one or more times, then an optional `else` (وإلا), then `end` (closing). |
| In code | `Parser.parse_if()` → nested `Node("If")` with one `end` for the whole chain |

```
if temperature? > 37 then
  print "high"
elif temperature? > 30 then
  print "warm"
else
  print "normal"
end

if score? >= 90 then
  print "A"
else if score? >= 80 then      -- exactly the same as elif
  print "B"
else
  print "C"
end
```

- `elif` and `else if` read as one chain: the next condition is evaluated only
  when the previous one is `false`, and the chain needs a single `end` (no
  nesting).
- An `elif` with no `if` before it, or one after `else`, is a syntax error with
  its line.

An `if` condition must be of type `truth` (a comparison), not a number: the
language rejects `if 5 then`, both in the type check and at run time.

---

## 7. Loops — "for each … do"

| Item | Detail |
|---|---|
| Nahw source | "لكل عنصر… افعل كذا": a prepositional phrase (لكل + noun) followed by an imperative verb. |
| Rule in Rabaa | `each` (لكل) + the loop variable + `in` (في) + the collection + `do` (أفعل) + `end`. |
| In code | `Parser.parse_each()` → `Node("Each")` |

```
each index? in from 1 to 5 do
  print index?
end

each person_name? in names? do
  print person_name?
end
```

And `while` (طول ما), a conditional loop that does not come directly from nahw
but is practically necessary:

```
while counter? < 3 do
  set counter? counter? + 1
end
```

**Scope:** a variable declared before the loop is visible inside it, and assigning
to it inside the loop changes the outer one (`total? total? + item?` inside `each`
updates `total?` itself). A new name declared inside the loop body lives only in
that block and is not visible after it. The interpreter and the compiler behave
the same way.

---

## 8. Definiteness — `:` for functions

| Item | Detail |
|---|---|
| Nahw source | The definite article (الـ) turns an indefinite noun into a known one. |
| Rule in Rabaa | A name with `:` is defined: a function known to the program, called by its name. |
| In code | `Parser.parse_funcdef()` → `Node("FuncDef")`; calls are `Node("Call")` |

```
sum_two: of left_value? and right_value!
  return left_value? + right_value!
end

print call sum_two with 3 and 4
```

---

## 9. Explicit types — the variable's type and the function's type

Types are **not** a nahw rule: they are an engineering addition. What comes
from nahw is **where they sit**: the type predicate in a nominal sentence
(`counter? number`), the preposition `of` for parameters, and `gives` (يعطي)
for the return type.

| Item | Detail |
|---|---|
| Shape | variable: `x? number` or `x? number 5` · parameter: `of left? number` · return: `gives number` |
| Types | `number` · `text` · `truth` · `list` · `map` · `any` · `list of <type>` |
| Checking | **at analysis time**, before any line runs: `TypeChecker` in `lang.py` |
| Result | on a type error the program does not run at all (exit code 1) |

```
counter? number 0
sum_two: of left? number and right? number gives number
  return left? + right?
end
```

What is checked:

- a variable's value matches its type, in declaration, `set`, `add` and `put`;
- call arguments match parameter types, and the argument count matches;
- `return` matches the declared return type after `gives`;
- operators: `+ - * / %` on numbers (`+` also on two texts or two lists);
  `< > <= >=` on two numbers or two texts; `and` `or` `not` on `truth`;
- `if` and `while` conditions are `truth`; `each` needs a list after `in`;
  `take` needs a numeric index for a list or a text, and a text key for a map;
- every name is declared before it is used.

The error message carries the line, the code, the problem, the expected type,
the type found, and how to fix it.

```
خطأ في الأنواع — السطر 3:
    set counter? "مش رقم"
المشكلة: «counter» نوعه number، والقيمة دي نوعها text.
المتوقع: قيمة من نوع number
اللي لقاه: text
الإصلاح: غيّر القيمة أو حوّلها.
```

(Error messages are in Arabic; keywords are English.)

---

## 10. Error handling — "try … if it happened …"

| Item | Detail |
|---|---|
| Nahw source | The construction of caution and exception: "حاول تعمل كذا، ولو حصل كذا اعمل كذا". |
| Rule in Rabaa | `try` (حاول) + block + `catch` (لو حصل خطأ) + a marked name receiving the error + `end`. |
| In code | `Parser.parse_try()` → `Node("Try")`, and `Interp.do_try()` |

```
try
  print call divide with 10 and 0
catch failure?
  print "error: " + failure?
end
```

- `catch` receives an **error record** with three fields: `kind` (`math`,
  `index`, `key`, `io`, `check`, or `error`), `message` (the text), and
  `line` (the line number). Read one with `take "kind" from problem?`.
- It catches **runtime** errors only (division by zero, index out of range,
  call depth, step count). Syntax and type errors stop the program before
  that, so there is nothing to catch.
- A `return` inside `try` leaves the function normally; it is not caught.

### Where the error is — line and column

Every error message says where it is: the line, and when the position is known
the column too, with a `^` marker under the offending word:

```
خطأ في الأنواع — السطر 2:
    print totl?
          ^
العمود: 7
المشكلة: «totl?» مش معرّف.
```

- Syntax errors always had the column; type errors now carry it as well.
- The column is on the error record as `col` (from `TypeChecker`), so the
  editor and tooling can point at the exact place.
- An unclosed block without `end` now points at the **block's opening line and
  column**, not at the last line of the file, and the message still names the
  block and its line.

---

## 11. Function rules (R1–R4)

Not from nahw: these are code-quality rules, and the language reviews them
itself before running.

| Rule | Name | Check | Limit |
|---|---|---|---|
| R1 | one function, one job | loops + conditionals + statements | one loop, two conditionals, 12 statements |
| R2 | no hidden side effects | `print` inside a function; writes to a name that is not a parameter or local; a function defined inside a function | zero |
| R3 | every function returns clearly | is there a `return`? a bare `return`? does every path return? | zero |
| R4 | names say the work | 3+ characters and not in the vague-name list (x, y, i, tmp, data, …) | zero |

`check` exits 1 on a violation; `run --strict` refuses to run; `rules` prints
the scorecard per function.

R1 is a heuristic, not a proof: a function inside the limits can still do more
than one job.

---

## 12. Reserved words

| Word | Nahw role | Kind |
|---|---|---|
| `print` `set` `add` `put` `take` `call` `return` `delete` `insert` `pop` | imperative verbs | verb |
| `if` `then` `else` `end` | conditional particle + linking fa + opposite + closing | tool |
| `each` `do` `while` | for each + do + as long as | loop tool |
| `try` `catch` | try + if it happened | exception tool |
| `gives` | gives (the return type) | type tool |
| `in` `from` `to` `with` `of` `at` | prepositions | particle |
| `and` `or` `not` | conjunctions and negation | particle |
| `number` `text` `truth` `list` `map` `any` | type names | type |
| `true` `false` | truth values | value |
| `?` `!` `:` | i'rab markers | marker |

A reserved word with an i'rab marker is a syntax error: `print? 5` is refused.

---

## 16. Changing lists, maps, and text

The verbal sentence carries the change, and the prepositions say what changes
where:

| Shape | Meaning | Example |
|---|---|---|
| `set <value> at <position> in <name?>` | assign one element | `set 5 at 0 in items?` |
| `delete <position> from <name?>` | remove one element | `delete 0 from items?` |
| `insert <value> at <position> in <name?>` | insert before the position | `insert 7 at 1 in items?` |
| `pop <position> from <name?>` | remove the element and return it | `set last? pop 0 from items?` |
| `take <position> from <name?>` | read one element (as before, now also for text and maps) | `take 0 from word?` |

**Positions start at 0, and a negative position counts from the end**: `-1` is
the last element, `-2` the one before it. `insert` takes any position from
`-length` to `length`, and `length` itself means "at the end".

| Item | Detail |
|---|---|
| Nahw source | A prepositional phrase belongs to the verb and can move; the verb (make / remove / insert / pull) + object + position + container |
| Rule in Rabaa | `at` is the position, `in` the container, `from` the source. The name after `in`/`from` must be a marked name, so what changes is the variable itself, not a copy |
| In code | `Parser.parse_verbal()` → `SetAt` / `Delete` / `Insert` / `Pop`, `Interp.do_set_at()` |

```
items? [3, 1, 2]
set 99 at 0 in items?     -- [99, 1, 2]
set 7 at -1 in items?     -- [99, 1, 7]
delete 1 from items?      -- [99, 7]
insert 5 at 1 in items?   -- [99, 5, 7]
last? pop -1 from items?  -- last? = 7, list = [99, 5]
```

### The map

| Shape | Meaning |
|---|---|
| `ages? map` | an empty map |
| `ages? {"ali": 30, "sara": 25}` | a map literal: the key is a quoted text |
| `set 31 at "ali" in ages?` | write a value at a key (a new key is added) |
| `take "ali" from ages?` | read a value |
| `delete "ali" from ages?` | remove a key |
| `pop "ali" from ages?` | remove the key and return its value |
| `"ali" in ages?` | is the key there? (the same `in` as lists) |
| `call count with ages?` | number of keys |
| `call keys with ages?` | the keys, in insertion order |

- Keys are always text: `set 5 at 1 in ages?` is a type error whose fix is
  `call text with key?`.
- Reading a missing key is a runtime error; its fix says to check with `in` first.
- `insert` on a map is refused: a map is written with `set ... at ... in`.
- A map prints as `{"ali": 30}`, keys in insertion order.

### Text

| Shape | Returns | Example |
|---|---|---|
| `take <position> from <text?>` | one character (a text) | `take 0 from "Rabaa"` → `R` |
| `call substring with <text> and <start> and <end>` | the slice, both ends included | `call substring with word? and 1 and 3` → `aba` |
| `call ord with <letter>` | the Unicode code point | `call ord with "R"` → `82` |
| `call chr with <code>` | the character | `call chr with 82` → `R` |
| `call upper with <text>` / `call lower with <text>` | upper / lower case | `call upper with "Rabaa"` → `RABAA` |

- Positions in text count characters, not bytes: `take 1 from "مرحبا"` → `ر`.
- Text **is not changed in place**: there is no `set "X" at 0 in word?`. Build a
  new text by joining with `substring`; the error message says exactly that.
- `ord` takes exactly one character, and `chr` takes a valid code point.

---

## 14. Compiling to C — how each rule becomes C

The compiler (`cbackend.py`) takes the same AST the interpreter uses. No new
grammar rules: same sentences, same meaning, different execution.

| Rule in Rabaa | In the interpreter (Python) | In C |
|---|---|---|
| nominal sentence (declaration) | scope dictionaries | `Value l_x = ...;` local, or `static Value g_x;` global |
| verbal `print` | write to stdout | `rabaa_print(v)` |
| `set` / `add` / `put` / `take` | update the dictionary | `rabaa_add_to` / `rabaa_put` / `rabaa_take` |
| `if` | run a block | `if (rabaa_truth(cond)) { ... } else { ... }` |
| `each` / `while` | Python loop | `for` over the list array / `while` |
| functions | function object + new scope | `static Value f_name(Value a, ...)` |
| types | checked before running | the same check before compiling; values stay dynamic in C |
| values | int/float/str/bool/list | `struct Value` with a tag and payload; a list is a dynamic array |
| text | str (characters) | UTF-8; `count` counts characters, not bytes |
| `try` / `catch` | Python exceptions | `setjmp` / `longjmp` with a handler stack |
| error messages | `RabaaError.render()` | the same shape: `rabaa_line` + a source-line table |

### try/catch in C — the hard part

C has no exceptions. What we did:

```c
typedef struct Handler { jmp_buf buf; struct Handler* prev; } Handler;
static Handler* rabaa_top = 0;
static void rabaa_raise(const char* msg) {
  /* copy msg */
  if (rabaa_top) longjmp(rabaa_top->buf, 1);   /* jump to the nearest handler */
  fprintf(stderr, "runtime error: %s\n", msg); exit(1);
}
```

Each `try` becomes:

```c
{ Handler h3; h3.prev = rabaa_top; rabaa_top = &h3;
  if (setjmp(h3.buf) == 0) {
    /* try body */
    rabaa_top = h3.prev;
  } else {
    rabaa_top = h3.prev;
    Value l_failure = v_text(rabaa_error);
    /* catch body */
  } }
```

A `return` inside a `try` restores `rabaa_top` before leaving, so no handler is
left pointing at a frame that has gone away.

### Memory — reference counting

Every value in C is owned: an expression returns ownership, a function
consumes its arguments, a local is released at the end of its block, and a
parameter at the end of the function. Texts carry a reference count before
their bytes; lists carry a count and own their items.

Result (from `benchmark/MEMORY.md`): a 100k-iteration program peaks at
**9.4 MB**; the same program with freeing disabled reaches **86 MB**; at 500k
iterations: **20.5 MB** vs **425 MB**. Memory stays essentially flat.

### Compiler limits (known and documented)

- **Numbers are `double`**: printing matches the interpreter on all 14
  examples, but is not guaranteed character-identical for arbitrary decimals
  (the interpreter uses Python's `repr`).
- **List equality is by content** in both the interpreter and the compiler
  (depth limit 100; comparison stops at cycles).
- **`%`**: the result takes the sign of the divisor (Python style), in the
  interpreter and in compiled code. It used to follow C in compiled code, so
  `(0 - 7) % 3` gave `-1` instead of `2`.
- **The counter counts loop passes** (while and each) with the same meaning
  in the interpreter and the compiler; the default is 2,000,000 passes
  (RABAA_MAX_STEPS).
- **A variable modified inside `try` and read in `catch`** is indeterminate
  (the C `setjmp`/`longjmp` rule). Do not rely on it.
- **The depth limit is 5000 calls (RABAA_MAX_DEPTH)** in the interpreter and in
  compiled code, with the same message and line number, set by the same
  environment variable. (Compiled code used to let the stack grow until the
  program crashed.)
- **Comparing nested values (`==`)** in compiled code has no depth limit and
  does not use the program stack (the worklist lives on the heap), and
  self-referential lists compare the way the interpreter compares them. (It used
  to return `false` for any nesting deeper than 100.)
- **Memory**: reference counting, not a garbage collector. Self-referential
  lists are never freed.
- **`try` and memory**: variables declared inside a `try` block are released
  when the error jumps to `catch` — only one of the two branches runs, so each
  value is released exactly once. What still leaks is a temporary that was
  mid-expression when the error hit (bounded by one expression per error, and
  it does not accumulate across loop iterations).
- **`call text with list`** has no fixed cap: the buffer grows up to 64 MB and then raises an error instead of cutting the text silently (it used to stop at 64 KB).
- **Maps in the compiler**: an entry array (key + value) in insertion order
  plus a hash index (FNV-1a, power-of-two buckets, collision chains). Deleting
  marks the slot dead and unlinks it from its chain; compaction happens on
  insert once dead slots outnumber live ones. Delete is O(1) apart from the
  chain length, lookup is O(1) on average, and the order matches the
  interpreter byte for byte (26 map programs are compared against it).
- **`upper` and `lower` in compiled code work on UTF-8**: A–Z, Latin-1 accented
  letters (é, ü, þ), Greek (including ς) and Cyrillic. Arabic letters have no
  case and stay as they are, same as the interpreter. Still not covered: Latin
  Extended-A (Ā, Œ), letters that expand to two characters (ß → SS), and accented
  Greek (ά → Ά); the interpreter folds those and compiled code leaves them.

---

## 15. Imports and built-in functions

### `use` — a verbal sentence

| Item | Detail |
|---|---|
| Shape | `use helpers` — the imperative verb "use" + its object (the module name) |
| Nahw source | A verbal sentence with an imperative and an object; the object here is a file name, not a variable, so it carries no i'rab marker |
| Rule | The loader looks for `helpers.rab` or `helpers.lang` next to the program, parses it, and places its sentences before the program's |
| In code | `Parser.parse_use()` + `_expand_imports()` in `lang.py` |

- **`export`** is a verbal sentence too: `export add_two and base!` — imperative
  verb plus its objects (the exported names). A module with `export` exposes only
  those names; a module without one exposes every top-level function and variable.
- **`use helpers for add_two and base!`** — `for` names just the parts you want
  instead of the whole module.
- **Nested paths**: `use lib/math2` reads `lib/math2.rab` (relative to the
  program's folder).
- A module is imported once; circular imports are detected: "circular import".
- A missing module is an error with its line.
- Every import failure is a language message: a name that is not exported,
  `export` of an undefined name, the same name in two modules, and a second
  incomplete import (which suggests one combined `use X for a and b`).
- Module line numbers are shifted after merging, so an error inside a module
  points at the right line.
- The C compiler receives the merged program, so interpreter and compiler agree.

### Built-in functions

All are called as a verbal sentence: `call` + the function name + `with` + args.

| Function | Arguments | Returns | What it does |
|---|---|---|---|
| `count` | list, text or map | number | length (characters for Arabic, not bytes), or the number of keys |
| `text` | any | text | convert to text |
| `number` | number or text | number | convert to number |
| `read_file` | path | text | read a whole file |
| `write_file` | path, text | truth | write a file |
| `read_line` | — | text | one line from stdin |
| `file_exists` | path | truth | does the file exist |
| `open_file` | path, mode | number | open a file and return a handle number: `"read"`, `"write"`, or `"append"` |
| `read_from` | handle, count | text | read a number of characters from a readable file; empty text at end of file |
| `write_to` | handle, text | truth | write text to a writable file |
| `close_file` | handle | truth | close an open file |
| `http_get` | url | text | HTTP GET over `http://` returning the response body (no TLS; an https URL is refused with a pointer to `https_get`) |
| `https_get` | url | text | HTTPS GET over `https://` with TLS, returning the response body |
| `call_c` | library, symbol, signature, arg list | per signature | call a function from a shared C library |
| `split` | text, separator | list | split text |
| `join` | list, separator | text | join text |
| `substring` | text, start, end | text | a slice, both ends included |
| `ord` | one character | number | the Unicode code point |
| `chr` | number | text | the character with that code point |
| `upper` | text | text | upper case |
| `lower` | text | text | lower case |
| `keys` | map | list | the map's keys, in order |
| `sort` / `sort_desc` | list | list | a sorted copy (numbers or texts), ascending / descending |
| `reverse` | list | list | a reversed copy |
| `min` / `max` | list | any | smallest / largest element |
| `round` | number | number | nearest integer, halves away from zero |
| `floor` / `ceil` | number | number | down / up |
| `abs` | number | number | absolute value |
| `now` | — | number | seconds since 1970 (UTC) |
| `today` / `clock` | — | text | UTC date `YYYY-MM-DD` / time `HH:MM:SS` |
| `date_text` | seconds | text | readable UTC date and time |
| `json_parse` | text | any | a language value from JSON text |
| `json_text` | any | text | JSON text from a value (insertion order) |
| `append_file` | path, text | truth | append text to a file |
| `read_lines` | path | list | the file's lines |
| `trim` | text | text | the text without leading and trailing spaces |
| `replace` | text, old, new | text | a new text with every `old` replaced |
| `starts_with` | text, prefix | truth | does the text start with it? |
| `ends_with` | text, suffix | truth | does it end with it? |
| `index_of` | text, piece | number | character position of the first match, or -1 |
| `repeat` | text, count | text | the text repeated (capped at one million characters) |
| `lines` | text | list | the text's lines |
| `check` | condition (truth), text | — | assertion: stops the program with your message when the condition is false |

The type checker has a signature table (`BUILTIN_SIGS`), so argument count and
types are checked before running, and the compiler emits the matching C call.

### Secure network — `https_get`

`https_get` fetches `https://` over TLS and verifies the server certificate:

```
body? call https_get with "https://example.com/"
print call count with body?
```

- Same rules as `http_get`: 10-second timeout, 10 MB body cap, and any status
  other than 200 is an error (404 included, with a clear message).
- The interpreter uses `http.client` + `ssl` from the Python standard library;
  the compiler uses `libcurl` through `dlopen` — no headers and no `-lcurl` at
  build time. Messages and errors match character for character.
- Certificates are always verified. For a server with a private certificate
  (an internal host or a test server), point `RABAA_CA_FILE` at your CA file;
  both engines honour it.
- Arabic errors for: not an `https://` URL, untrusted certificate, failed TLS
  handshake, unknown host, closed port, timeout, oversized body, non-200 status.
- `libcurl` must be present at run time: Linux `libcurl.so.4` · macOS
  `libcurl.dylib` · Windows `libcurl.dll`. When it is missing you get a clear
  message saying how to install it.
- `http_get` refuses an `https://` URL and points at `https_get`, and the other
  way round.

### Calling C libraries — `call_c`

`call_c` calls any function in any shared C library on the machine, with no
extra packages and no headers:

```
print call call_c with "libm.so.6" and "sqrt" and "number(number)" and [9.0]
print call call_c with "libc.so.6" and "strlen" and "int(text)" and ["hello"]
```

- Four arguments: library name (or path), symbol, signature, argument list.
- The signature is the return type followed by the argument types in
  parentheses. Types: `number` (double) · `int` (64-bit) · `text` (UTF-8) ·
  `none` (return only). Examples: `number(number)` · `text(text, int)` · `none()`.
- The interpreter calls through ctypes; the compiler emits `dlopen` + `dlsym`
  and a direct call with the exact type. Both produce the same messages,
  character for character.
- A library is opened once and its handle cached; the compiler caches the
  symbol per call site.
- An `int` argument must be a whole number: a fractional one is an error, not
  a silent round.
- A `text` return must be valid UTF-8 and not a null pointer; otherwise you get
  a clear error (the interpreter decodes strictly, the compiler validates with
  the same rules).
- In the compiler the library, symbol and signature must be written literally
  (the interpreter also accepts variables).
- The compiler stops the build when the signature is malformed or the argument
  count differs; the interpreter stops at run time with the same message text.
- Linking: programs with `call_c` need a dynamic build. When `dlopen` is not in
  the default link (glibc before 2.34, Android), the build retries with `-ldl`.
  A static binary cannot open libraries.
- Library names: Linux `libm.so.6` and `libc.so.6` · macOS `libm.dylib` and
  `libc.dylib` · Windows `msvcrt.dll` · Android `libc.so`.
- `call_c` runs real C code: a function that writes to the wrong memory will
  crash the program. Use it with functions you know, and try the interpreter
  first.

---

## 12b. Keyword languages — English, Arabic, any language

Reserved words are not hard-coded: each language is a dictionary in
`keywords/<code>.json`, and the loader merges them at run time.

- A word without a marker (`?`/`!`) is mapped to its internal meaning from the
  merged table, so a program can be all English, all Arabic, or mixed.
- A word with a marker stays an identifier, so `نص?` is a variable even though
  `نص` means `text`.
- English is unchanged (`en.json` maps every word to itself).
- The active language comes from the file extension (`prog.ar.lang`) or a
  first-line `-- lang: ar`, default English; it drives output (the formatter),
  not what the parser accepts.
- **Adding a language is a new JSON file**, no interpreter or compiler change.
  `tests/keywords.py` adds a fake language in a temp directory and runs a
  program with it in both engines.
- `and` = `و` and `false` = `غلط` are still under review by the language owner;
  changing them is a one-line edit in `keywords/ar.json`.

---

## 13. Limits of the mapping — what is not taken from nahw

The language takes the **structure of the Arabic sentence** (order, role
markers, prepositions and conjunctions, conditionals, loops). It does not take
morphology, nor all of i'rab.

- **Accusative and genitive as separate markers**: we use `!`, `?` and `:`
  instead of the three case vowels, because keywords are English and markers
  must be visible.
- **Morphology**: plurals, duals, gender, derivation. There are five types
  plus `any`.
- **Vowel-based i'rab**, estimated and local i'rab: none.
- **Free fronting of subject and object**: order after the verb is flexible
  for the object and prepositional phrases, but the verb must come first.
- **Explicit types and error handling**: engineering additions, not nahw; only
  their shape is borrowed (the type predicate, `of`, `gives`, `try`/`catch`).
