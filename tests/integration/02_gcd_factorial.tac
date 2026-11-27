a := 48
b := 18
L1:
t1 := a != b
ifFalse t1 goto L2
t2 := a > b
ifFalse t2 goto L3
t3 := a - b
a := t3
goto L4
L3:
t4 := b - a
b := t4
L4:
goto L1
L2:
print a
n := a
fact := 1
L5:
t5 := n > 1
ifFalse t5 goto L6
t6 := fact * n
fact := t6
t7 := n - 1
n := t7
goto L5
L6:
t8 := a == 6
t9 := fact == 720
t10 := t8 && t9
t11 := fact < 100
t12 := !t11
t13 := t10 && t12
valid := t13
print fact
print valid
