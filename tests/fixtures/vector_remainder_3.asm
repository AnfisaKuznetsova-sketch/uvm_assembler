# Пример 3. Большие значения, включая максимальную константу.

# Вектор A, ячейки 300–308.
acc = 8388607
mem[300] = acc
acc = 8000000
mem[301] = acc
acc = 65536
mem[302] = acc
acc = 65535
mem[303] = acc
acc = 4097
mem[304] = acc
acc = 4096
mem[305] = acc
acc = 1048576
mem[306] = acc
acc = 1048577
mem[307] = acc
acc = 8388606
mem[308] = acc

# Вектор B, ячейки 309–317.
acc = 4096
mem[309] = acc
acc = 1000003
mem[310] = acc
acc = 257
mem[311] = acc
acc = 256
mem[312] = acc
acc = 1024
mem[313] = acc
acc = 4096
mem[314] = acc
acc = 65535
mem[315] = acc
acc = 524288
mem[316] = acc
acc = 8388607
mem[317] = acc

# Вектор C, ячейки 318–326.
acc = 300
acc = mem[acc]
acc = acc % mem[309]
mem[318] = acc

acc = 301
acc = mem[acc]
acc = acc % mem[310]
mem[319] = acc

acc = 302
acc = mem[acc]
acc = acc % mem[311]
mem[320] = acc

acc = 303
acc = mem[acc]
acc = acc % mem[312]
mem[321] = acc

acc = 304
acc = mem[acc]
acc = acc % mem[313]
mem[322] = acc

acc = 305
acc = mem[acc]
acc = acc % mem[314]
mem[323] = acc

acc = 306
acc = mem[acc]
acc = acc % mem[315]
mem[324] = acc

acc = 307
acc = mem[acc]
acc = acc % mem[316]
mem[325] = acc

acc = 308
acc = mem[acc]
acc = acc % mem[317]
mem[326] = acc
