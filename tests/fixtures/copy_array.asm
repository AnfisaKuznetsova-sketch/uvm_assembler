# Разместить исходный массив в ячейках 100–103.
acc = 17
mem[100] = acc
acc = 256
mem[101] = acc
acc = 4096
mem[102] = acc
acc = 0
mem[103] = acc

# Скопировать массив в ячейки 104–107.
acc = 100
acc = mem[acc]
mem[104] = acc
acc = 101
acc = mem[acc]
mem[105] = acc
acc = 102
acc = mem[acc]
mem[106] = acc
acc = 103
acc = mem[acc]
mem[107] = acc
