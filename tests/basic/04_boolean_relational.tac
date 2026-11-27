a := 5
b := 10
t1 := a < b
t2 := b >= 10
t3 := t1 && t2
c1 := t3
t4 := a > b
t5 := a <= 5
t6 := t4 || t5
c2 := t6
t7 := true && false
t8 := false || t7
c3 := t8
t9 := a != b
t10 := 5 == 5
t11 := t9 == t10
c4 := t11
print c1
print c2
print c3
print c4
