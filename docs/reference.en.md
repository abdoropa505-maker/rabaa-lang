# Rabaa reference

> Generated from the code by `tools/gen_docs.py`.
> Do not edit by hand: `tests/docs.py` fails if this file does not match the code.

## Commands

| Command | What it does |
|---|---|
| `./rabaa` | Open the REPL, one line at a time |
| `rabaa FILE` | Run a program |
| `rabaa run --strict FILE` | Run and reject function-rule violations |
| `rabaa check FILE` | Check syntax and types without running |
| `rabaa trace FILE` | Run and print every statement executed |
| `rabaa rules FILE` | Function-rule counts |
| `rabaa explain FILE` | Structural description of the program |
| `rabaa why FILE` | Ready prompt to explain an error |
| `rabaa debug FILE` | Debugger: step by step and breakpoints |
| `rabaa fmt FILE` | Format the code |
| `rabaa pkg ...` | Local package manager |
| `rabaa build FILE` | Compile to C and build an executable |
| `rabaa serve` | Local JSON service |

## Reserved words

`add` `and` `any` `at` `call` `catch` `delete` `do` `each` `elif` `else` `end` `export` `false` `for` `from` `gives` `if` `in` `insert` `list` `map` `not` `number` `of` `or` `pop` `print` `put` `return` `set` `take` `text` `then` `to` `true` `truth` `try` `use` `while` `with`

### Keywords by language

Every keyword in each language dictionary (`keywords/<code>.json`). Adding a language is a new file, no code change.

| Internal meaning | العربية | English |
|----------------|------------|------------|
| `add` | `زوّد` | `add` |
| `and` | `و` | `and` |
| `any` | `أي` | `any` |
| `at` | `عند` | `at` |
| `call` | `نادي` | `call` |
| `catch` | `امسك` | `catch` |
| `delete` | `امسح` | `delete` |
| `do` | `اعمل` | `do` |
| `each` | `لكل` | `each` |
| `elif` | `وإذا` | `elif` |
| `else` | `وإلا` | `else` |
| `end` | `نهاية` | `end` |
| `export` | `صدّر` | `export` |
| `false` | `غلط` | `false` |
| `for` | `لأجل` | `for` |
| `from` | `من` | `from` |
| `gives` | `يعطي` | `gives` |
| `if` | `لو` | `if` |
| `in` | `في` | `in` |
| `insert` | `أدخل` | `insert` |
| `list` | `قائمة` | `list` |
| `map` | `قاموس` | `map` |
| `not` | `ليس` | `not` |
| `number` | `رقم` | `number` |
| `of` | `عن` | `of` |
| `or` | `أو` | `or` |
| `pop` | `اسحب` | `pop` |
| `print` | `اطبع` | `print` |
| `put` | `حط` | `put` |
| `return` | `رجّع` | `return` |
| `set` | `ضع` | `set` |
| `take` | `خد` | `take` |
| `text` | `نص` | `text` |
| `then` | `إذن` | `then` |
| `to` | `إلى` | `to` |
| `true` | `صح` | `true` |
| `truth` | `منطقي` | `truth` |
| `try` | `حاول` | `try` |
| `use` | `استخدم` | `use` |
| `while` | `طالما` | `while` |
| `with` | `مع` | `with` |

## Built-in functions

Called as `call NAME with ...`.

| Function | Arguments | Returns | What it does |
|---|---|---|---|
| `abs` | number | number | Absolute value |
| `append_file` | text, text | truth | Append text to a file |
| `args` | — | list | Program arguments after the file name |
| `call_c` | text, text, text, list | any value | Call a C library function: library, symbol, signature, args |
| `ceil` | number | number | Ceiling: smallest integer not less than the value |
| `check` | truth, text | nothing | Assertion: stop the program when the condition is false |
| `chr` | number | text | The character for a code point |
| `clock` | — | text | UTC time as HH:MM:SS |
| `close_file` | number | truth | Close an open file |
| `count` | any value | number | Length: list items, text characters, or map keys |
| `date_text` | number | text | Readable date and time from seconds |
| `ends_with` | text, text | truth | Does the text end with this? |
| `exit` | number | nothing | Stop the program with an exit code |
| `file_exists` | text | truth | Does the file exist? |
| `floor` | number | number | Floor: largest integer not greater than the value |
| `http_get` | text | text | HTTP GET over http:// returning the response body (no TLS) |
| `https_get` | text | text | HTTPS GET over https:// with TLS, returning the response body |
| `index_of` | text, text | number | First position of a text inside another |
| `join` | list, text | text | Join a list of texts with a separator |
| `json_parse` | text | any value | Language value from JSON text |
| `json_text` | any value | text | JSON text from a value |
| `keys` | map | list | Map keys in order |
| `lines` | text | list | Split text into lines |
| `lower` | text | text | Lowercase |
| `max` | list | any value | Largest item in a list |
| `min` | list | any value | Smallest item in a list |
| `now` | — | number | Seconds since 1970 (UTC) |
| `number` | any value | number | Convert text or a number to a number |
| `open_file` | text, text | number | Open a file and return a handle number (read, write, append) |
| `ord` | text | number | Unicode code point of a character |
| `pow` | number, number | number | Base raised to a power |
| `read_file` | text | text | Read a whole file as text |
| `read_from` | number, number | text | Read a number of characters from an open file (empty text at end) |
| `read_line` | — | text | One line from standard input |
| `read_lines` | text | list | File lines as a list |
| `repeat` | text, number | text | Repeat a text a number of times |
| `replace` | text, text, text | text | Replace every occurrence of a text |
| `reverse` | list | list | Reversed copy |
| `round` | number | number | Nearest integer (half away from zero) |
| `sign` | number | number | Sign of a number: -1, 0 or 1 |
| `slice` | list, number, number | list | Part of a list (start and count) |
| `sort` | list | list | Sorted copy, ascending |
| `sort_desc` | list | list | Sorted copy, descending |
| `split` | text, text | list | Split text by a separator into a list |
| `sqrt` | number | number | Square root (non-negative) |
| `starts_with` | text, text | truth | Does the text start with this? |
| `substring` | text, number, number | text | Substring between two positions (inclusive) |
| `sum` | list | number | Sum of a list of numbers |
| `text` | any value | text | Convert any value to text |
| `today` | — | text | UTC date as YYYY-MM-DD |
| `trim` | text | text | Trim whitespace from both ends |
| `upper` | text | text | Uppercase |
| `write_file` | text, text | truth | Write text to a file (replaces it) |
| `write_stderr` | text | truth | Write to stderr instead of stdout |
| `write_to` | number, text | truth | Write text to an open file |

## Markers

`?` (or the Arabic `؟`) marks a variable, `!` a constant, `:` a definition.

