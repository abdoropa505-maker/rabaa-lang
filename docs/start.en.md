# Start in ten minutes

Rabaa's keywords are English, but its sentence structure comes from Arabic
grammar: a verbal sentence starts with the verb, a nominal sentence is a topic
and a predicate, and the marker at the end of a name (`?` or `!`) decides its
role.

> Every example here is executed by the test suite (`tests/docs.py`), so if the
> language changes and an example stops working, the test fails.

## 1. Run your first program

```rabaa
print "Hello from Rabaa"
```

```out
Hello from Rabaa
```

## 2. Variables and constants

`?` marks a variable (it can change), `!` marks a constant (it cannot).

```rabaa
name? "Sara"
count! 3
print name?
print count!
```

```out
Sara
3
```

## 3. Conditions

```rabaa
age? 20
if age? >= 18 then
  print "adult"
else
  print "minor"
end
```

```out
adult
```

## 4. Loops

```rabaa
total? 0
each n? in from 1 to 5 do
  add n? to total?
end
print total?
```

```out
15
```

## 5. Functions

```rabaa
double: of value? number gives number
  return value? * 2
end

print call double with 21
```

```out
42
```

## 6. Lists and maps

```rabaa
names? ["Ali", "Sara"]
ages? {"Ali": 30, "Sara": 25}
print call count with names?
print take 0 from names?
print take "Ali" from ages?
```

```out
2
Ali
30
```

## 7. Errors

```rabaa
try
  print 10 / 0
catch problem?
  print "error (" + (take "kind" from problem?) + "): " + (take "message" from problem?)
end
```

```out
error (math): قسمة على صفر.
```

The value `catch` receives is a record with `kind` (`math`, `index`, `key`, `io`, `check`, or `error`), `message` (the text), and `line` (the line number).

## 8. A program as a tool

```rabaa
print call args
call write_stderr with "warning"
call exit with 0
```

```out
[]
```

## 9. From a file to an executable

```
python3 lang.py prog.lang        # run it
python3 lang.py build prog.lang  # build a standalone executable
./prog                            # runs without Python
```

## 10. Where next

- Full reference: `docs/reference.en.md`.
- Examples: `examples/`, all of them run in the test suite.
- Grammar and known limits: `GRAMMAR.en.md`.
