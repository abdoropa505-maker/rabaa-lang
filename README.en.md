# Rabaa (رِباع)

A programming language whose **keywords are English** and whose **structure is
Arabic nahw (grammar)**: verbal sentences (verb + subject + object), nominal
sentences (topic + predicate), and i'rab — a word's role is marked by a
marker at its end, not by its position.

The interpreter is pure Python (standard library only). It reads a `.lang`
file, executes it and prints the result. It also has static type checking
before running, function rules, and error handling written as an Arabic
grammatical form.

Language owner: **Abdelrahman Rabaa**.

Try it in the browser without installing anything: **https://rabaa-a00.pages.dev**

## Start in ten minutes

- English: [`docs/start.en.md`](docs/start.en.md)
- Full guide (Arabic): [`docs/guide.ar.md`](docs/guide.ar.md)
- Arabic: [`docs/start.ar.md`](docs/start.ar.md)
- Full reference (generated from the code): [`docs/reference.en.md`](docs/reference.en.md) · [`docs/reference.ar.md`](docs/reference.ar.md)

```
python3 lang.py examples/07_fibonacci.lang
```

```
0
1
1
2
3
5
8
13
21
34
55
```

## Quick start

```bash
cd rabaa-lang
python3 lang.py examples/01_hello.lang
python3 tests/run_tests.py
```

Python 3.8+. No third-party packages.

## Install

```bash
pip install rabaa      # from PyPI
rabaa --version
```

On PyPI: <https://pypi.org/project/rabaa/>. From inside the folder:
`pip install .` / `pipx install .`.

Then `rabaa` works from any folder: `rabaa file.lang`, `rabaa build file.lang`,
`rabaa check file.lang`. Without installing, from inside the folder:
`python3 lang.py file.lang`, or `./rabaa` on Linux/macOS, or `rabaa.cmd` on
Windows.

`build` needs a C compiler on the machine. When there is none, the message says
so and says how to install one. The compiler name comes from `--cc gcc`, or
`RABAA_CC=gcc`, or `cc` by default.

## A full example

```python
-- 13 — explicit types: variable type and function type, checked before running
sum_two: of left? number and right? number gives number
  return left? + right?
end

average_of: of numbers? list gives number
  if (call count with numbers?) == 0 then
    return 0
  end
  total? 0
  each number_value? in numbers? do
    add number_value? to total?
  end
  return total? / call count with numbers?
end

print call sum_two with 3 and 4
print call average_of with [10, 20, 30, 41]
```

```
$ python3 lang.py examples/13_types.lang
0
أنواع صريحة
true
[]
7
25.25
5
```

## Commands

| Command | What it does |
|---|---|
| `./rabaa` (no argument) | Open the REPL, line by line |
| `python3 lang.py file.lang` | Run the program |
| `python3 lang.py run --strict file.lang` | Run, refuse if a function rule is broken |
| `python3 lang.py check file.lang` | Syntax + types + function rules, without running |
| `python3 lang.py trace file.lang` | Run and print every executed sentence with its line |
| `python3 lang.py rules file.lang` | Function-rule scorecard for the whole program |
| `python3 lang.py explain file.lang` | Structural (shape) description, in Egyptian Arabic |
| `python3 lang.py explain --prompt file.lang` | Ready prompt for a model to explain intent |
| `python3 lang.py why file.lang` | Ready prompt for a model to explain an error |
| `python3 lang.py debug file.rab` | Debugger: step, breakpoints |
| `python3 lang.py pkg ...` | Package manager: init / add / install / list / remove |
| `python3 lang.py build file.rab` | Compile to C and build an executable |
| `python3 lang.py serve` | Local JSON service (standard library only) |

Exit codes: `0` ok, `1` error or rule violation, `2` usage or file problem.

## Compiling to C — same program, native executable

```bash
./rabaa build examples/11_primes.lang        # or: python3 lang.py build ...
./examples/11_primes                          # the executable runs on its own
```

- The compiler (`cbackend.py`) takes the same AST the interpreter uses, emits
  C, and `cc -O2` builds a Linux executable.
- **All 36 examples produce byte-identical output** from the interpreter and
  from the compiled binary (that is a test in `tests/run_tests.py`).
- **Maps compile**: an entry array in insertion order plus a hash index (text
  compare, collision chains, compaction on delete). Output matches the
  interpreter byte for byte; `tests/features.py` checks 26 map programs plus a refused build.
- Numbers are C `double`; printing matches the interpreter (integral values as
  integers, decimals with `%.15g`).
- `try`/`catch` uses `setjmp`/`longjmp`: each `try` pushes a handler, and
  `rabaa_raise` longjmps to the nearest one.
- The compiler refuses programs with type errors, exactly like the interpreter.

### Speed (same machine, best of two runs)

| Program | Interpreter | Compiled (C) | Python | Compiled vs interpreter |
|---|---|---|---|---|
| Fibonacci 30 | 20.62 s | 0.055 s | 0.191 s | ×376 |
| Primes up to 20000 | 4.65 s | 0.027 s | 0.047 s | ×175 |
| Tally 100,000 words over a 300-key map | 1.54 s | 0.024 s | 0.041 s | ×65 |

Details in `benchmark/SPEED.md`.

## REPL — try it without a file

```bash
./rabaa
```

```
رِباع — اكتب سطر وشف النتيجة. .help بيقول الأوامر، .quit بيخرج.
>>> count? number 5
count = 5
>>> set count? 10
count = 10
>>> print count? + 1
11
>>> 2 + 3
5
>>> .vars
  count = 10
>>> .quit
```

| Command | What it does |
|---|---|
| `.help` | commands and examples |
| `.load file` | load and run a file in the same session |
| `.vars` | show current variables and values |
| `.quit` | exit (or Ctrl-D) |

State persists between lines; blocks continue on following lines with a
`... ` prompt; a bare expression is evaluated and printed; errors keep the
full detailed message.

## Packages — `rabaa pkg`

A package is a folder holding a `.rab` file named after the package (or
several files, each a module), optionally with a `rabaa.json` carrying its
version.

```bash
rabaa pkg init shop                      # create rabaa.json
rabaa pkg add mathkit --from ../mathkit  # copy into rabaa_modules/mathkit-1.2.0
rabaa pkg list                           # show packages and versions
rabaa pkg install                        # reinstall everything from rabaa.json
rabaa pkg remove mathkit                 # remove it
```

Module lookup order: **(1)** `name.rab` or `name.lang` next to the program,
**(2)** any installed package under `rabaa_modules/`.

## Debugger — step by step

```bash
./rabaa debug examples/19_debug.lang
```

```
مصحح رِباع — h للأوامر، s خطوة، c كمّل، q خروج.
→ السطر 2: total? 0
(مصحح) s
→ السطر 3: each index? in from 1 to 3 do
(مصحح) v
  total = 0  (عام)
(مصحح) b 4
  نقطة توقف على السطر 4.
(مصحح) c
→ السطر 4: add index? to total?
(مصحح) q
خرجت من المصحح.
```

| Command | What it does |
|---|---|
| `s` / `step` | execute one sentence |
| `c` / `continue` | run to the next breakpoint or the end |
| `b N` | breakpoint on line N |
| `b name` | breakpoint on **entering a function** |
| `d N` / `d name` | remove a line or function breakpoint |
| `bl` | list breakpoints (lines and functions) |
| `p expr` | evaluate an expression in the current scope (`p total? + 1`, `p call double with 3`) |
| `v` / `vars` | variables and values |
| `l` / `list` | source lines around the current line |
| `q` / `quit` | leave the debugger |

Evaluation with `p` never stops inside itself: an expression that calls a
function does not open a new breakpoint while it is being evaluated.

## The language in five minutes

### Nominal sentence: declaration

```python
counter? number        -- mutable variable of type number
limit? number 100      -- type + initial value
greeting? "hello"      -- mutable variable with a text value
pi_value! 3.14159      -- constant: cannot change afterwards
items? list            -- list
ages? map              -- map (text keys)
```

### Verbal sentence: verb first

```python
print greeting?
set counter? 10
add 5 to counter?      -- same as: add to counter? 5
put "pen" in items?
print take 0 from items?
print call count with items?
set 5 at 0 in items?   -- assign one element
delete 0 from items?   -- remove one element
```

### Lists, maps, and text

```python
-- list mutation: assign, remove, insert, pop. Positions start at 0, -1 is last
items? [3, 1, 2]
set 99 at 0 in items?     -- [99, 1, 2]
delete 1 from items?      -- [99, 2]
insert 5 at 1 in items?   -- [99, 5, 2]
last? pop -1 from items?  -- last? = 2, list = [99, 5]

-- a map: text keys, any values
ages? {"ali": 30, "sara": 25}
set 31 at "ali" in ages?          -- change a value
set 40 at "omar" in ages?         -- a new key
print take "ali" from ages?       -- 30
print "omar" in ages?             -- true
print call keys with ages?        -- [ali, sara, omar]
print call count with ages?       -- 3
delete "sara" from ages?

-- text: a character, a slice, case, ord/chr
word? "Rabaa"
print take 0 from word?                              -- R
print call substring with word? and 1 and 3          -- aba
print call upper with word?                          -- RABAA
print call ord with "R"                              -- 82
print call chr with 82                               -- R
```

Text positions count characters, not bytes (`take 1 from "مرحبا"` → `ر`), and
text is never changed in place: build a new text by joining with `substring`.

### Text functions

| Function | Returns |
|---|---|
| `call trim with text?` | the text without leading and trailing spaces |
| `call replace with text? and old? and new?` | a new text with every `old` replaced by `new` |
| `call starts_with with text? and prefix?` | does the text start with this? |
| `call ends_with with text? and suffix?` | does it end with this? |
| `call index_of with text? and piece?` | character position of the first match, or `-1` |
| `call repeat with text? and count?` | the text repeated (capped at one million characters) |
| `call lines with text?` | the text's lines as a list |

And `each` over text walks one character at a time:

```python
each letter? in "رباع" do
  print letter?
end
```

### Markers (i'rab)

| Marker | Meaning | Example |
|---|---|---|
| `?` | mutable (mu'rab: changes) | `total?` |
| `!` | constant (mabni: fixed) | `limit!` |
| `:` | definite: a function | `sum_two:` |

```python
limit! 100
set limit! 50     -- error: a constant (mabni) never changes
set 42 total?     -- works: the marker says total? is the name, not the order
```

### Condition and loops

```python
if temperature? > 37 then
  print "high"
else
  print "normal"
end

each index? in from 1 to 5 do
  print index?
end

while counter? < 3 do
  set counter? counter? + 1
end
```

### Functions

```python
sum_two: of left_value? and right_value!
  return left_value? + right_value!
end

print call sum_two with 3 and 4
```

### Explicit types

```python
counter? number 0
sum_two: of left? number and right? number gives number
  return left? + right?
end
```

Types are checked **at analysis time**, before running: a type error means the
program never runs. Types: `number`, `text`, `truth`, `list`, `map`, `any` — and
the element type too: `list of number`, `list of text`, `list of truth`,
`list of map`, `list of any`.

```python
scores? list of number [90, 80]
put 70 in scores?                  -- fine
print (take 0 from scores?) + 5    -- 95: take from list of number gives number
put "text" in scores?              -- type error, the program never runs
```

```
خطأ في الأنواع — السطر 4:
    put "نص" in scores?
المشكلة: «scores» قائمة من نوع number، ومينفعش نحط فيها text.
المتوقع: قيمة من نوع number
اللي لقاه: text
الإصلاح: غيّر القيمة، أو حوّلها: call number with value?
```

The element type is checked in the initial value, `put`, `set ... at`, `insert`,
`add`, and in a call argument written as a list literal.

```
$ python3 lang.py tests/errors/e07_type_mismatch.lang
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 3:
    set counter? "مش رقم"
المشكلة: «counter» نوعه number، والقيمة دي نوعها text.
المتوقع: قيمة من نوع number
اللي لقاه: text
الإصلاح: غيّر القيمة أو حوّلها.
```

(Error messages are in Arabic; the language keywords are English.)

### Error handling

```python
try
  print call divide with 10 and 0
catch failure?
  print "error: " + failure?
end
```

```
$ python3 lang.py examples/14_error_handling.lang
5
حصل خطأ: قسمة على صفر.
حصل خطأ: الموضع 7 بره القائمة اللي طولها 3.
البرنامج كمّل لآخره
```

`catch` receives the runtime error message as `text`. It catches runtime
errors only; syntax and type errors stop the program before that.

### Prepositions and conjunctions

`in` (في), `from` (من), `to` (إلى), `with` (مع), `of` (لِ),
`and` (و), `or` (أو), `not` (لا).

## Memory — reference counting

Compiled programs free their memory: every value is owned, a local is
released at the end of its block, a parameter at the end of its function, and
lists release their items. On `examples/17_memory.lang`:

| Iterations | With freeing | Without freeing (`-DRABAA_NO_FREE`) |
|---|---|---|
| 100000 | **9.4 MB** | 86.2 MB |
| 500000 | **20.5 MB** | 424.9 MB |

Output is identical in both cases; only memory differs. Numbers from
`benchmark/MEMORY.md`, reproducible with `python3 benchmark/speed/memory.py`.

List equality is now **by content** in both the interpreter and the compiler:
`[1, 2, 3] == [1, 2, 3]` is `true` in both.

## Files, input, and imports

### `use` — importing a module

```python
use summarize          -- imports summarize.rab from the same folder
```

A module is a `.rab` (or `.lang`) file with functions and variables; it is
merged into the program at load time.

- **A module with `export`** exposes only the names it lists:
  `export add_two and base!`. Everything else stays private.
- **A module without `export`** exposes all of its top-level functions and
  variables (0.13.0 behaviour).
- **`use helpers for add_two and base!`** imports just those names.
- **Nested paths** work: `use lib/math2` reads `lib/math2.rab`.
- **Importing the same module twice** is fine as long as the second import asks
  for names the first did not bring; the error suggests one combined import.

Every failure is a language message with its line and a fix:

| Case | Message |
|---|---|
| missing module | «مش لاقي الوحدة «x».» plus the expected path |
| circular import | «استيراد دائري: «x» بيرجع لملف فوقه.» |
| `export` of an undefined name | «الوحدة «x» بتصدّر «y» وهو مش معرّف فيها.» |
| importing a name that is not exported | «الوحدة «x» مش بتصدّر «y».» plus the exported names |
| the same name in two modules | «الاسم «z» موجود في «x» و«y» كمان.» |
| a second, incomplete import | «الوحدة «x» اتستوردت قبل كده، والأسماء دي ما جتش معاها» |

`use` is not available in the REPL (there is no file); the message says so and
suggests running a program from a file.

### Built-in functions

| Function | What it does |
|---|---|
| `call read_file with path?` | read a whole text file |
| `call write_file with path? and content?` | write text to a file |
| `call file_exists with path?` | does the file exist? |
| `call read_line` | read one line from stdin |
| `call split with text? and sep?` | split text into a list |
| `call join with list? and sep?` | join a list into text |
| `call substring with text? and start? and end?` | a slice, both ends included |
| `call ord with letter?` | the Unicode code point |
| `call chr with code?` | the character with that code point |
| `call upper with text?` / `call lower with text?` | upper / lower case |
| `call keys with map?` | the map's keys, in order |
| `call sort with list?` / `call sort_desc with list?` | a new sorted list (numbers or texts) |
| `call reverse with list?` | a new reversed list |
| `call min with list?` / `call max with list?` | the smallest / largest element |
| `call round with number?` | nearest integer, halves away from zero |
| `call floor with number?` / `call ceil with number?` | down / up |
| `call abs with number?` | absolute value |
| `call now` / `call today` / `call clock` | epoch seconds / `YYYY-MM-DD` / `HH:MM:SS` (UTC) |
| `call date_text with seconds?` | readable date and time from epoch seconds |
| `call json_parse with text?` | a language value from JSON text |
| `call json_text with value?` | JSON text from a value |
| `call append_file with path? and text?` | append text to a file |
| `call read_lines with path?` | the file's lines as a list |

Files are read and written inside the project folder only: the path goes
through `realpath` and is compared with the root (the working directory, or
`RABAA_FILE_ROOT`), and anything outside it raises an `io` error. Limits: 16
million characters for one text (`RABAA_MAX_TEXT_LEN`), one million items for
one list (`RABAA_MAX_LIST_LEN`), and 16 MB for one file
(`RABAA_MAX_FILE_BYTES`).

This is an intentional change in 1.0.1: an older program that reads or writes
files outside the project folder, or calls a local server, needs
`RABAA_FILE_ROOT` or `RABAA_HTTP_ALLOW_PRIVATE=1`.

### Network — `http_get` and `https_get`

```
page? call https_get with "https://example.com/"
print call count with page?
```

- `http_get` for `http://`, `https_get` for `https://` with TLS.
- Both cap the body at 10 MB, time out after 10 seconds, and treat any status
  other than 200 as an error.
- Compiled code does https through libcurl via `dlopen`, so the build needs no
  headers and no `-lcurl`.
- Certificates are verified; for a private certificate set `RABAA_CA_FILE`.
- Internal addresses (localhost, private networks, 169.254.169.254) are
  refused unless you open them with `RABAA_HTTP_ALLOW_PRIVATE=1`, and
  `RABAA_HTTP_HOSTS` restricts requests to a list of hosts.

### C libraries — `call_c`

Any function in any shared C library on the machine, with no extra packages
and no headers:

```
print call call_c with "libm.so.6" and "sqrt" and "number(number)" and [9.0]
print call call_c with "libc.so.6" and "strlen" and "int(text)" and ["hello"]
```

```out
3
5
```

- Four arguments: library name, symbol, signature, and the argument list.
- The signature names the return type and the argument types: `number`
  (double) · `int` (64-bit) · `text` (UTF-8) · `none`. Example: `text(text, int)`.
- The interpreter calls through ctypes; the compiler emits `dlopen` + `dlsym`
  and a direct typed call, so output and errors match character for character.
- In the compiler the library, symbol and signature must be written literally.
- Details and limits: `GRAMMAR.en.md`, the `call_c` section.

### A real program: read, process, write

```python
use summarize

input_path? "examples/data/numbers.txt"
output_path? "examples/data/report.txt"

content? call read_file with input_path?
lines? call split with content? and "\n"

count_value? call non_empty_count with lines?
total? call number_total_of with lines?
average? total? / count_value?

report? "count: " + (call text with count_value?) + "\n"
call write_file with output_path? and report?
print report?
```

The interpreter and the compiled binary produce byte-identical output; both
read `examples/data/numbers.txt` and write `examples/data/report.txt`.

### User input

```python
print "your name:"
person_name? call read_line
print "hello " + person_name?
```

## Editor — `editor.html`

One HTML file that opens in the browser with no server and no internet:
syntax highlighting (verbs, types, texts, comments, numbers, marked names),
autocomplete over the language words and built-ins (Ctrl+Space, arrows and
Enter), line numbers, Tab as two spaces, automatic indentation after
`then`/`do`/a function header, a **Format** button (Ctrl+Enter) that matches
`fmt`, and a **Quick check** button for unbalanced brackets, quotes and
mismatched `end`.

The editor reuses the language's own word lists, and a test fails when the
language grows a word the editor does not know.

## Infinite-loop protection

A program that passes the limit stops with a clear message carrying the line
number and the line where the loop started, in both the interpreter and the
compiled binary. The counter counts loop passes (each `while` round, each
`each` item), not statements, and it means the same thing in both: the same
program runs or stops with the same limit and the same message. The default is
2,000,000 passes and it can be changed with the `RABAA_MAX_STEPS` environment
variable.

## Formatter — `fmt`

```bash
python3 lang.py fmt file.lang          # print formatted source
python3 lang.py fmt --write file.lang  # rewrite the file in place
python3 lang.py fmt --check file.lang  # check only: exit 1 if it needs formatting
```

Two spaces per level, `end` closes a level, `else/elif/catch` return to the
parent level, trailing spaces are removed and repeated blank lines collapse.
Comments and texts are kept as they are, and expressions are never rewritten,
so formatting cannot change behaviour.

## I'rab — full Arabic case analysis (`i3rab`)

A complete analysis tool: give it an Arabic sentence, and it reports each
word's type, position, case, case marker and the reason.

```bash
python3 lang.py i3rab "كتبَ الطالبُ الدرسَ."
python3 lang.py i3rab --json "الطالبُ مجتهدٌ."
python3 lang.py i3rab --file sentences.txt
```

Each word in the JSON carries `word`, `bare`, `kind`, `position`, `case`,
`marker`, `reason`, next to the sentence `type` and an `unsupported` list.

Supported: nominal sentences (مبتدأ/خبر, prepositional predicates, delayed
subject, adjective, حال, تمييز, مضاف إليه), verbal sentences (فعل/فاعل/مفعول به,
attached subject pronouns), إنّ and كان families, the present tense in all
three cases (including الأفعال الخمسة), dual and sound plurals, the five nouns
(الأسماء الخمسة), diptotes (الممنوع من الصرف), pronouns and demonstratives, and
attached prepositions (بالبيت، للمدرسة).

Anything the analyzer cannot settle is reported as **«مش مدعومة»** with its
reason in `unsupported`; it never guesses.

## Errors

Every error message carries: the line, the code, what is wrong, what is
expected, and how to fix it. There is no bare "syntax error".

```
$ python3 lang.py tests/errors/e02_const_reassign.lang
خطأ وقت التنفيذ — السطر 3:
    set limit_value! 50
المشكلة: «limit_value!» ثابت (مبني على السكون)، والثابت ما بيتغيّرش.
المتوقع: متغيّر بعلامة ?
الإصلاح: عرّفه بعلامة ? بدل !، أو غيّر اسمه.
```

## Function rules — the language reviews each function

| Rule | Name | Check |
|---|---|---|
| R1 | One function, one job | one loop, two conditionals, 12 statements max |
| R2 | No hidden side effects | no `print` inside a function, no writes to outside names |
| R3 | Every function returns clearly | a value on every path |
| R4 | Names say the work | 3+ characters, not in the vague-name list |

`check` exits 1 on a violation; `run --strict` refuses to run; `rules` prints
the scorecard.

## Tracing

```
$ python3 lang.py trace examples/07_fibonacci.lang
[تتبع] بداية التنفيذ: examples/07_fibonacci.lang
[تتبع] السطر 2 · تعريف دالة · fibonacci: of position?
[تتبع] السطر 10 · تكرار: each · each index? in from 0 to 10 do
  [تتبع] السطر 11 · جملة فعلية: print · print call fibonacci with index?
...
[تتبع] نهاية التنفيذ: 930 خطوة
```

Trace goes to stderr; program output stays clean on stdout.

## The intent layer — plainly

The language understands **shape**: syntax, types, function rules, where the
error is. It does **not** understand intent. The interpreter does not claim to
know what the programmer was trying to do.

- `explain file.lang` prints a **structural** description in Egyptian Arabic,
  built from the syntax tree: what the program contains, what each sentence
  does, and which parts have unclear intent (vague names, unused parameters,
  unused functions, magic numbers in comparisons, a program that prints
  nothing). That is reading the shape, not understanding intent.
- `explain --prompt file.lang` and `why file.lang` assemble a **structured
  prompt**: the code, the error, the surrounding lines, the language rules and
  the question. That prompt goes to a model, and the model is what says
  "you were trying to do X, the error happened because Y, the correct code is
  Z".

So the smart layer works when someone works through an AI assistant, not
inside the language.

## Library (API)

`lang.py` is a library before it is a script: every analysis and run function
returns a JSON-ready `dict`, without printing and without `sys.exit`.

```python
import lang

r = lang.run_source("total? 5\nprint total? + 1\n")
# {"ok": True, "output": "6\n", "error": None, "violations": [],
#  "type_errors": [], "steps": 2, "trace": [], "path": "<code>"}

a = lang.analyze_source('counter? number\nset counter? "x"\n')
# {"ok": False, "type_errors": [{"line": 2, "expected": "number", "found": "text", ...}]}

e = lang.explain_source("print 5\n")                 # {"text": "..."}
p = lang.explain_source("print 5\n", prompt=True)    # {"prompt": "..."}
w = lang.why_source("print x\n")                     # {"prompt": "... [الخطأ] ..."}
lang.api_info()                                       # interface description
```

| Function | Returns |
|---|---|
| `analyze_source(source, path)` | `ok`, `error`, `type_errors[]`, `violations[]`, `functions`, `statements` |
| `run_source(source, path, trace=False)` | `ok`, `output`, `error`, `type_errors[]`, `violations[]`, `steps`, `trace[]` |
| `explain_source(source, path, prompt=False)` | `text` or `prompt`, plus `notes[]` |
| `why_source(source, path, error_text=None)` | `prompt` |
| `api_info()` | interface and rules description |

## Local service (serve)

```bash
python3 lang.py serve --port 8000
```

```
Rabaa service running on http://127.0.0.1:8000
key: Xy7...              (generated each run, or set it with --token)
```

- It listens on `127.0.0.1` only. There is no option to listen on the network.
- Every request must carry the key in an `X-Rabaa-Token` header (or `?token=`).
- Browser requests are refused (any `Origin` or `Referer`), the body must be
  `Content-Type: application/json`, and the host name must be `127.0.0.1` or
  `localhost`.

```
GET  /health          service and interface description
POST /run             {"code": "...", "path": "prog.lang", "trace": false}
POST /check           {"code": "..."}
POST /explain         {"code": "...", "prompt": false}
POST /why             {"code": "...", "error": "saved error text (optional)"}
```

```bash
curl -s -X POST http://127.0.0.1:8000/run \
  -H 'X-Rabaa-Token: THE-KEY' -H 'Content-Type: application/json' \
  -d '{"code": "print 1 + 1"}'
```

`200` ok, `422` when the program has an error or rule violation, `400` for a
bad request, `401` missing or wrong key, `403` browser or disallowed host,
`415` body is not JSON. Code size limit 200 KB. No model inside the service:
it returns the structural analysis.

### The editor with the service — `serve --editor`

```bash
python3 lang.py serve --editor
```

```
المحرر: http://127.0.0.1:8000/?token=Xy7...
```

- The service serves `editor.html` itself, same origin, so the full check works
  in the browser with no CORS and no WASM build.
- The key is injected into the page, and the editor strips it from the address
  after load (`history.replaceState`), so it stays out of history and logs.
- The only browser request accepted is one whose origin is the service itself
  (same `Host`, same `Origin`). Any other `Origin` is still 403, and the key is
  required in every case.
- The editor checks half a second after you stop typing, marks offending lines
  with ⚠ in the gutter, and shows the line and column in the status bar.
- If the page was opened from disk or the server goes away, the bar above stays
  amber and says **"الفحص الكامل متوقف"** (full check stopped) on screen — not a
  console line. The editor keeps working with bracket checking only.

## Road to a server

**Ready now**

- A complete interpreter in one library (`lang.py`) with a clean dict/JSON API.
- A local service (`serve`) answering four routes, zero external dependencies.
- Syntax, type and function-rule checks without running, execution tracing,
  and a rule scorecard.
- A **structural** intent layer that assembles a structured prompt.

**Needs a model**

- Real understanding of intent: "what was the programmer trying to do" and
  "what is correct".
- The service returns a structured text; the model answers. No model inside
  the language.

**Needs a real server** (design, not implemented)

- **Execution isolation**: the current service runs user code in the same
  process. On a public server that is dangerous. Each request needs a
  container (Docker/Firecracker/nsjail) with time and memory limits.
- **Protection**: authentication, API keys, rate limits, audit log.
- **Model keys** stay on the server, never in the client.
- **Storage**: SQLite or Redis for limits and caching.
- **HTTPS**, a domain name, and monitoring.

**Expected cost** (rough design numbers, not a quote, and they change)

| Item | Estimate |
|---|---|
| Small server (1 vCPU / 1GB) | $5–10 per month; limited free tiers exist |
| Execution isolation | the same server at first, or a simple container service |
| Model: one `explain` request | 2–4k input tokens and 300–800 output ≈ under one cent |
| 1000 explanation requests | roughly $1–5, depending on the model |
| Storage and limits | close to zero at first (SQLite) |

## Tests

```bash
python3 tests/run_tests.py
```

CI runs the same suite on Linux and Windows. On Linux, `run_tests.py` also runs
`tests/sanitize.py`: it builds a program with networking (`https_get`) and a C
library call (`call_c`) under `-fsanitize=address`, runs it, and fails on any
ASan report or on output that differs from the interpreter. Memory bugs often
pass locally and surface on a newer glibc — exactly what happened with
`https_get` (`malloc(): invalid next->prev_inuse`). The 50-iteration
`https_get` loop in `tests/features.py` is part of the permanent suite, not a
one-off run.


```
المجموع: 149 اختبار، 149 ناجح، 0 فاشل
```

The phase 2 suite on its own (45 cases in 4 groups):

```bash
python3 tests/phase2.py
```

Coverage: 36 example programs (output compared against recorded files in
`tests/expected/`), type and function-rule checks on every program, the rule
scorecard, tracing, 8 error programs (syntax, constant, missing `end`, runtime
type, wrong arity, rule violation, static type, wrong argument type),
`--strict` refusal, `explain`/`why`, importing the library, and the `serve`
service.

## Error-message benchmark

`benchmark/` compares our error messages against CPython on the same ten
programs with the same thirty deliberate mistakes. Read `benchmark/RESULTS.md`.
Headline: Rabaa 2.60 / 3, Python 2.33 / 3. We are clearly better on type
errors (static, with expected and found types) and on bracket errors; Python
is better on misspelled names because it suggests the nearest name.

## Files

| File | Contents |
|---|---|
| `lang.py` | The interpreter: lexer, parser, type checker, evaluator, function rules, tools, service |
| `cbackend.py` | The Rabaa-to-C compiler |
| `rabaa` | Command-line wrapper (`./rabaa build ...`) |
| `GRAMMAR.md` / `GRAMMAR.en.md` | Every grammar rule, its Arabic-nahw source, and how it became a language rule |
| `README.md` | This file, in Arabic |
| `examples/` | 25 runnable example programs + two modules (`summarize.rab`, `text_tools.rab`) + data |
| `tests/debugger.py` | Debugger tests: commands, breakpoints, exit (21 cases) |
| `tests/diagnostics.py` | Line and column in type and syntax errors, unclosed-block position (8 cases) |
| `tests/sanitize.py` | AddressSanitizer build of a program with networking and a C call (Linux CI step) |
| `tests/run_tests.py` | The test suite |
| `tests/expected/` | Recorded output for every example |
| `tests/errors/` | Programs with deliberate errors |
| `tests/phase1.py` | Phase 1: `else if`, standard library, error safety (54 cases) |
| `tests/phase2.py` | Phase 2: modules, full text support, explicit types (45 cases) |
| `tests/phase3.py` | Phase 3: full i'rab analysis (32 cases) |
| `i3rab.py` | The i'rab analyzer: type, position, case and marker per word |
| `formatter.py` | The code formatter (`fmt`) |
| `tests/phase4.py` | Loop protection, formatter, error columns and suggestions (18 cases) |
| `editor.html` | The editor: highlighting, autocomplete, quick check, format |
| `tests/editor.py` | Editor tests (21 cases, including word-list parity and the full-check functions) |
| `tests/serve_editor.py` | `serve --editor`: key, same-origin, and `/check` with line and column (15 cases) |
| `benchmark/` | Error-message comparison with Python, plus speed and memory measurements |
| `CHANGELOG.md` | Version history |
| `VERSION` | Current version |
| `LICENSE` | MIT license, with the author's copyright notice |

## Version and license

- Current version: see `VERSION` (0.18.0).
- License: all rights reserved by the language owner, Abdelrahman Rabaa — see
  `LICENSE`.
- The repository is private until its owner decides otherwise.

The new features have their own suite (87 cases: success, boundaries, errors):

```bash
python3 tests/features.py
```

## Known limits (things that do not work)

- **Call arguments extend to the end of the expression**: `call count with numbers? == 0`
  treats the comparison as the argument. Use parentheses: `(call count with numbers?) == 0`.
- **Nested calls need parentheses.**
- **Indices start at 0** (`take 0 from list?`), and a negative index counts
  from the end (`-1` is the last element).
- **Text is never changed in place**: `replace` returns a new text.
- **No closures, no nested functions.**
- **No `break` or `continue`.** Imports are from local `.rab` files only; there
  is no package ecosystem beyond `rabaa pkg`.
- **Element types do not nest**: `list of list` is refused (use `list of any`).
- **Execution limits**: call depth 5000 (`RABAA_MAX_DEPTH`), 2,000,000 loop
  passes (`RABAA_MAX_STEPS`), range max 100,000.
- **No depth limit in the C backend**: a program deeper than 5000 calls stops
  in the interpreter but may run as a compiled binary (depends on the machine
  stack).
- **`catch` receives only the error message text**; there is no error type.
- **R1 is a heuristic** (counting loops, conditionals, statements), not a proof.
- **Printing**: `3.0` prints as `3`, and decimals use Python's `repr`.
