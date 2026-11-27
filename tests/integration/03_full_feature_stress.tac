x := 100
fib_prev := 0
fib_curr := 1
step := 2
verified := false
L1:
t1 := step <= 10
ifFalse t1 goto L2
t2 := fib_prev + fib_curr
next_val := t2
fib_prev := fib_curr
fib_curr := next_val
t3 := step + 1
step := t3
goto L1
L2:
t4 := -25
x$1 := t4
t5 := -x$1
t6 := t5 * 2
t7 := t6 / 5
scaled := t7
t8 := scaled >= 10
t9 := scaled <= 10
t10 := t8 && t9
ifFalse t10 goto L3
x$2 := 999
print x$2
L3:
print scaled
t11 := x == 100
t12 := fib_curr == 55
t13 := t11 && t12
t14 := !false
t15 := false || t14
t16 := t13 && t15
verified := t16
ifFalse verified goto L4
print fib_curr
print x
print verified
goto L5
L4:
print 0
L5:
