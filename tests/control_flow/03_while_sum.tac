i := 1
total := 0
L1:
t1 := i <= 5
ifFalse t1 goto L2
t2 := i * i
t3 := total + t2
total := t3
t4 := i + 1
i := t4
goto L1
L2:
print total
print i
