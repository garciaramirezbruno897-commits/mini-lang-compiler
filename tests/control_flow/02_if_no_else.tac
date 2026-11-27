acc := 5
add_ten := true
add_hundred := false
ifFalse add_ten goto L1
t1 := acc + 10
acc := t1
L1:
ifFalse add_hundred goto L2
t2 := acc + 100
acc := t2
L2:
print acc
