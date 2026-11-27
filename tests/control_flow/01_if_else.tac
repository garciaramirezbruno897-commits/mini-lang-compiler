x := 4
y := 9
t1 := x < y
ifFalse t1 goto L1
z := 1
goto L2
L1:
z := 0
L2:
print z
t2 := x > 10
ifFalse t2 goto L3
grade := 3
goto L4
L3:
t3 := x == 4
ifFalse t3 goto L5
grade := 2
goto L6
L5:
grade := 1
L6:
L4:
print grade
