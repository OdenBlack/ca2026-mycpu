# T1 Q1 - UART_DIVIDER=4

The difference of 41,658 - 33,624 = 8,034 instructions includes the fixed UART output cost and the repeated polls while the FIFO is full. Ignoring the fixed cost, I estimate that the program will retire about 8,034 / 2 = 4,017 fewer instructions. I predict cycles = instret = 41,658 - 4,017 = 37,641.
