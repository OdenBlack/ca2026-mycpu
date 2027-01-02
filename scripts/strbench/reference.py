"""Walk linked RV32 reference paths and charge stalls to consuming instructions."""
from collections import defaultdict
import re
import subprocess

SYMBOL = dict(null="empty", rt="rt", picos="picos_memcmp", pico2="pico2_memcmp",
              word="words", four="four")
VARIANTS = ("Forward", "Stall", "EarlyBranch")
BRANCH = {"beq", "bne", "bltu", "bgeu"}
LOAD = {"lw", "lbu"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Instruction:
    def __init__(self, pc, op, args):
        self.pc, self.op, self.args = pc, op, args
        a = args.split(",")
        self.dst, self.src, self.target = a[0], (), None
        if op in BRANCH:
            self.dst, self.src, self.target = None, a[:2], int(a[2], 16)
        elif op == "jal":
            self.target = int(a[1], 16)
        elif op in LOAD or op == "jalr":
            offset, reg = a[1].rstrip(")").split("(")
            self.src, self.imm = [reg], int(offset, 0)
        elif op in ("addi", "andi", "srli"):
            self.src, self.imm = [a[1]], int(a[2], 0)
        elif op in ("add", "sub", "or", "slt"):
            self.src = a[1:]


class Pipeline:
    def __init__(self, variant):
        self.variant = variant
        self.clock = 0
        self.writers = {}
        self.parts = defaultdict(Counter)

    def issue(self, ins, piece, taken=False, other=0):
        # clock is the earliest ID issue slot. Concurrent dependencies overlap.
        early = self.variant == "EarlyBranch"
        at_id = early and (ins.op in BRANCH or ins.op == "jalr")
        wait = 0
        cause = None
        for reg in ins.src:
            if reg in self.writers:
                when, load, producer = self.writers[reg]
                gap = 3 if self.variant == "Stall" else 1 + int(load) + int(at_id)
                delay = when + gap - self.clock
                if delay > wait:
                    wait = delay
                    cause = (producer.pc, producer.op, reg, self.clock-when, gap)
        self.clock += wait
        if ins.dst and ins.dst != "zero":
            self.writers[ins.dst] = self.clock, ins.op in LOAD, ins
        flush = (1 if early else 2) if taken else 0
        self.clock += 1 + flush + other
        part = self.parts[piece, ins.pc]
        part.add(taken, wait, flush, other)
        if cause:
            part.dependencies[cause] += 1


class Counter:
    def __init__(self):
        self.instret = self.taken = self.load_use = self.flush = self.other = 0
        self.dependencies = defaultdict(int)

    def add(self, taken, wait, flush, other):
        self.instret += 1
        self.taken += int(taken)
        self.load_use += wait
        self.flush += flush
        self.other += other

    def counts(self, times):
        cycles = self.instret + self.load_use + self.flush + self.other
        return dict(cycles=cycles*times, instret=self.instret*times, divider=0,
                    taken=self.taken*times, trap=0, load_use=self.load_use*times,
                    flush=self.flush*times, i_wait=0, d_wait=0, other=self.other*times)


def disassemble(elf):
    dump = subprocess.check_output(
        ["riscv-none-elf-objdump", "-d", "-M", "no-aliases", elf], text=True)
    symbols = {name: int(addr, 16) for addr, name in
               re.findall(r"^([a-f0-9]+) <([^>]+)>:", dump, re.M)}
    code = {}
    for line in dump.splitlines():
        m = re.match(r"\s*([a-f0-9]+):\s+[a-f0-9]{8}\s+(\S+)\s+(\S+)", line)
        if m:
            pc, op, args = m.groups()
            code[int(pc, 16)] = Instruction(int(pc, 16), op, args)
    return symbols, code


def harness(symbols, code, calls, variant):
    def call(name):
        matches = [pc for pc, ins in code.items() if ins.op == "jal" and
                   ins.dst == "ra" and ins.target == symbols[name]]
        require(len(matches) == 1, name)
        return matches[0]

    init, stop = call("bench_mark_start")+4, call("bench_mark_stop")
    start = symbols["hpm_start"]
    enable = next((p for p in range(start, start+512, 4) if p in code and
                   code[p].args == "zero,mcountinhibit,zero" and code[p].op == "csrrw"), None)
    end = symbols["bench_mark_stop"]
    require(enable and code[enable+4].args == "zero,0(ra)" and
            code[end].args == "a5,zero,2045" and
            code[end+4].args == "zero,mcountinhibit,a5", "marker layout")
    loop = init
    while loop < stop and code[loop].op == "addi":
        loop += 4
    ops = [code[p].op for p in range(loop, stop, 4)]
    common = "lw addi addi addi jalr slt srli sub".split()
    branch = code[stop-4]
    special = ops == common + ["add", "bne"]
    if special:
        # GCC emits an out-of-line counter assignment and jump for CALLS=2.
        extra = branch.target
        require(calls == 2 and code[extra].args == f"{branch.src[0]},zero,1"
                and code[extra+4].op == "jal" and code[extra+4].target == loop,
                "two-call loop")
    else:
        require(ops == common + ["addi","add","bne"] and branch.target == loop,
                "unknown harness shape")
    reg = branch.src[0]
    require(any(code[p].args == f"{reg},zero,{calls}" and code[p].op == "addi"
                for p in range(init-12, loop, 4)), "CALLS mismatch")
    if special:
        require(any(i.op == "addi" and i.args == f"{branch.src[1]},zero,1"
                    for p,i in code.items() if symbols["main"] <= p < init), "loop limit")
    pipe = Pipeline(variant)
    pipe.issue(code[enable+4], "enable_return", True, other=2)
    for p in range(init, loop, 4):
        pipe.issue(code[p], "init")
    for j in range(calls):
        for p in range(loop, loop+16, 4):
            pipe.issue(code[p], "arguments")
        pipe.issue(code[loop+16], "indirect_call", True)
        # Taken jalr/ret separate the two streams. Stall has two flush slots.
        # EarlyBranch has one, but the return value is ALU-produced and the
        # next consumer is slt in EX. The reference never reads the link early.
        pipe.writers.clear()
        for p in range(loop+20, stop-4, 4):
            pipe.issue(code[p], "normalize_and_loop")
        pipe.issue(branch, "normalize_and_loop", j+1 < calls)
        if special and j == 0:
            pipe.issue(code[extra], "loop_continue")
            pipe.issue(code[extra+4], "loop_continue", True)
    pipe.issue(code[stop], "stop_call", True)
    pipe.issue(code[end], "disable")
    pipe.issue(code[end+4], "disable", other=2)
    return pipe.parts


def walk(code, base, variant, case, trace=None):
    """Evaluate the reference instruction subset with the benchmark's input bytes."""
    n, a, b, k, x, y = (int(case[key]) for key in "n a1 a2 k b1 b2".split())
    require(0 <= k <= n <= 4096 and 0 <= min(a,b) <= max(a,b) < 32, "invalid case")
    require(k == n or (x != y and 0 <= min(x,y) <= max(x,y) <= 255), "mismatch bytes")
    left, right = 0x10000+a, 0x20000+b
    data = bytearray((b"abcdefghijklmnopqrstuvw" * (1+n//23))[:n])
    buffers = {left: data, right: data.copy()}
    if k < n:
        buffers[left][k], buffers[right][k] = x, y
        if k+1 < n:
            buffers[left][k+1], buffers[right][k+1] = y, x
    regs = dict(zero=0, a0=left, a1=right, a2=n)
    pipe = Pipeline(variant)
    pc = base
    phase = "entry"
    for _ in range(20*n+128):
        if trace is not None:
            trace.append(pc)
        ins = code[pc]
        op, dst = ins.op, ins.dst
        if op == "jalr":
            require(ins.args == "zero,0(ra)", "unexpected indirect jump")
            pipe.issue(ins, "return", True)
            return pipe.parts
        values = [regs[r] for r in ins.src]
        jump = False
        if op == "jal":
            require(dst == "zero", "nested call")
            jump = True
        elif op in BRANCH:
            u, v = values
            jump = {"beq":u==v, "bne":u!=v, "bltu":u<v, "bgeu":u>=v}[op]
        elif op in LOAD:
            size = 4 if op == "lw" else 1
            addr = values[0]+ins.imm
            origin = right if addr >= right else left
            idx = addr-origin
            require(addr % size == 0 and 0 <= idx <= n-size, "invalid load")
            regs[dst] = int.from_bytes(buffers[origin][idx:idx+size], "little")
            phase = "block_loop" if size == 4 else "byte_loop"
        elif op in ("addi","andi"):
            regs[dst] = ((values[0]+ins.imm) if op == "addi" else
                         (values[0] & ins.imm)) & 0xffffffff
        elif op in ("add","sub","or"):
            u, v = values
            regs[dst] = {"add":u+v, "sub":u-v, "or":u|v}[op] & 0xffffffff
            if op == "sub":
                phase = "mismatch_exit"
        else:
            raise ValueError(f"unsupported {op} at {pc:#x}")
        pipe.issue(ins, phase, jump)
        pc = ins.target if jump else pc+4
    raise ValueError("reference failed to return")
