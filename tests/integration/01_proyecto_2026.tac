x := 1
sum := 0
L1:
t1 := x <= 3
ifFalse t1 goto L2
t2 := sum + x
sum := t2
t3 := x + 1
x := t3
goto L1
L2:
t4 := sum == 6
ok := t4
ifFalse ok goto L3
print sum
goto L4
L3:
print 0
L4:
