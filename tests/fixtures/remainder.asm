# 17 % 5 = 2. Промежуточный делитель хранится в ячейке 150.
acc = 5
mem[150] = acc
acc = 17
acc = acc % mem[150]
mem[200] = acc

# 24 % 6 = 0. Делимое кратно делителю.
acc = 6
mem[150] = acc
acc = 24
acc = acc % mem[150]
mem[201] = acc

# 4 % 9 = 4. Делимое меньше делителя.
acc = 9
mem[150] = acc
acc = 4
acc = acc % mem[150]
mem[202] = acc

# 0 % 7 = 0. Нулевое делимое.
acc = 7
mem[150] = acc
acc = 0
acc = acc % mem[150]
mem[203] = acc

# 8388607 % 4096 = 4095. Максимальная константа.
acc = 4096
mem[150] = acc
acc = 8388607
acc = acc % mem[150]
mem[204] = acc
