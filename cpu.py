MASK = 0xFFFFFFFFFFFFFFFF
BIT63 = 0x8000000000000000


class RAM:
    def __init__(self, size):
        if size <= 0:
            raise ValueError("RAM size must be positive")
        self.mem = [0] * size

    def read(self, addr):
        if not 0 <= addr < len(self.mem):
            raise RuntimeError("Memory out of bounds")
        return self.mem[addr]

    def write(self, addr, value):
        if not 0 <= addr < len(self.mem):
            raise RuntimeError("Memory out of bounds")
        self.mem[addr] = value & MASK

    def size(self):
        return len(self.mem)


class TinyCPU:
    def __init__(self, ram):
        self.reg = [0] * 128
        self.reg_count = 128
        self.pc = 0
        self.ram = ram
        self.sp = ram.size() - 1

        self.flags = {
            "Z":  0,   # Zero
            "C":  0,   # Carry
            "N":  0,   # Negative
            "V":  0,   # Overflow
            "D":  0,   # Decimal mode
            "DF": 0    # Direction flag
        }

    # -------------------------
    # Helpers
    # -------------------------

    def check_reg(self, r):
        if not 0 <= r < self.reg_count:
            raise RuntimeError(f"Invalid register index: {r}")

    def update_zn(self, value):
        self.flags["Z"] = int(value == 0)
        self.flags["N"] = int((value & BIT63) != 0)

    def pack_flags(self):
        return (
            (self.flags["Z"]  << 0) |
            (self.flags["C"]  << 1) |
            (self.flags["N"]  << 2) |
            (self.flags["V"]  << 3) |
            (self.flags["D"]  << 4) |
            (self.flags["DF"] << 5)
        )

    def unpack_flags(self, value):
        self.flags["Z"]  = (value >> 0) & 1
        self.flags["C"]  = (value >> 1) & 1
        self.flags["N"]  = (value >> 2) & 1
        self.flags["V"]  = (value >> 3) & 1
        self.flags["D"]  = (value >> 4) & 1
        self.flags["DF"] = (value >> 5) & 1

    # -------------------------
    # Execution Loop
    # -------------------------

    def run(self, program):
        try:
            while self.pc < len(program):
                instr = program[self.pc]
                try:
                    self.execute(instr)
                except RuntimeError:
                    print(f"FAULT @ {hex(self.pc)}")
                    break
                self.pc += 1
        except Exception as e:
            print("Fatal error:", e)

    # -------------------------
    # Execute
    # -------------------------

    def execute(self, instr):
        op = instr[0]

        # ---- Control Flow ----

        if op == "NOP":
            pass

        elif op == "HLT":
            raise RuntimeError("HALT")

        elif op == "JMP":
            _, addr = instr
            self.pc = addr - 1

        elif op == "JMP_REL":
            _, offset = instr
            self.pc += offset - 1

        elif op == "JE":
            _, addr = instr
            if self.flags["Z"] == 1:
                self.pc = addr - 1

        elif op == "JE_REL":
            _, offset = instr
            if self.flags["Z"] == 1:
                self.pc += offset - 1

        elif op == "JNE_REL":
            _, offset = instr
            if self.flags["Z"] == 0:
                self.pc += offset - 1

        elif op == "BNE":
            _, addr = instr
            if self.flags["Z"] == 0:
                self.pc = addr - 1

        elif op == "JG":   # signed >
            _, addr = instr
            if self.flags["Z"] == 0 and self.flags["N"] == self.flags["V"]:
                self.pc = addr - 1

        elif op == "JL":   # signed <
            _, addr = instr
            if self.flags["N"] != self.flags["V"]:
                self.pc = addr - 1

        elif op == "JA":   # unsigned >
            _, addr = instr
            if self.flags["C"] == 1 and self.flags["Z"] == 0:
                self.pc = addr - 1

        elif op == "JAE":  # unsigned >=
            _, addr = instr
            if self.flags["C"] == 1:
                self.pc = addr - 1

        elif op == "JB":   # unsigned <
            _, addr = instr
            if self.flags["C"] == 0:
                self.pc = addr - 1

        elif op == "JBE":  # unsigned <=
            _, addr = instr
            if self.flags["C"] == 0 or self.flags["Z"] == 1:
                self.pc = addr - 1

        # ---- Subroutines / Interrupts ----

        elif op == "JSR":
            _, addr = instr
            if self.sp < 0:
                raise RuntimeError("Stack overflow")
            self.ram.write(self.sp, self.pc)
            self.sp -= 1
            self.pc = addr - 1

        elif op == "RTS":
            if self.sp >= self.ram.size() - 1:
                raise RuntimeError("Stack underflow")
            self.sp += 1
            self.pc = self.ram.read(self.sp)

        elif op == "CALL":
            _, addr = instr
            if self.sp < 0:
                raise RuntimeError("Stack overflow")
            self.ram.write(self.sp, self.pc)
            self.sp -= 1
            self.pc = addr - 1

        elif op == "RET":
            if self.sp >= self.ram.size() - 1:
                raise RuntimeError("Stack underflow")
            self.sp += 1
            self.pc = self.ram.read(self.sp)

        elif op == "RET_N":
            _, n = instr
            if self.sp >= self.ram.size() - 1:
                raise RuntimeError("Stack underflow")
            self.sp += 1
            self.pc = self.ram.read(self.sp)
            self.sp += n

        elif op == "INT":
            _, addr = instr
            if self.sp < 1:
                raise RuntimeError("Stack overflow")
            self.ram.write(self.sp, self.pack_flags())
            self.sp -= 1
            self.ram.write(self.sp, self.pc)
            self.sp -= 1
            self.pc = addr - 1

        elif op == "IRET":
            if self.sp >= self.ram.size() - 2:
                raise RuntimeError("Stack underflow")
            self.sp += 1
            self.pc = self.ram.read(self.sp)
            self.sp += 1
            self.unpack_flags(self.ram.read(self.sp))

        # ---- Stack ----

        elif op == "PUSH":
            _, r = instr
            self.check_reg(r)
            if self.flags["DF"] == 0:
                if self.sp < 0:
                    raise RuntimeError("Stack overflow")
                self.ram.write(self.sp, self.reg[r])
                self.sp -= 1
            else:
                if self.sp >= self.ram.size():
                    raise RuntimeError("Stack overflow")
                self.sp += 1
                self.ram.write(self.sp, self.reg[r])

        elif op == "POP":
            _, r = instr
            self.check_reg(r)
            if self.flags["DF"] == 0:
                if self.sp >= self.ram.size() - 1:
                    raise RuntimeError("Stack underflow")
                self.sp += 1
                value = self.ram.read(self.sp)
            else:
                if self.sp <= 0:
                    raise RuntimeError("Stack underflow")
                value = self.ram.read(self.sp)
                self.sp -= 1
            self.reg[r] = value
            self.update_zn(value)

        elif op == "PUSHF":
            if self.sp < 0:
                raise RuntimeError("Stack overflow")
            self.ram.write(self.sp, self.pack_flags())
            self.sp -= 1

        elif op == "POPF":
            if self.sp >= self.ram.size() - 1:
                raise RuntimeError("Stack underflow")
            self.sp += 1
            self.unpack_flags(self.ram.read(self.sp))

        # ---- Memory ----

        elif op == "LOAD":
            _, r, addr = instr
            self.check_reg(r)
            value = self.ram.read(addr)
            self.reg[r] = value
            self.update_zn(value)

        elif op == "STORE":
            _, r, addr = instr
            self.check_reg(r)
            self.ram.write(addr, self.reg[r])

        elif op == "LOAD_IND":
            _, r, base, offset = instr
            self.check_reg(r)
            self.check_reg(base)
            offset &= MASK
            addr = (self.reg[base] + offset) % self.ram.size()
            value = self.ram.read(addr)
            self.reg[r] = value
            self.update_zn(value)

        elif op == "STORE_IND":
            _, r, base, offset = instr
            self.check_reg(r)
            self.check_reg(base)
            offset &= MASK
            addr = (self.reg[base] + offset) % self.ram.size()
            self.ram.write(addr, self.reg[r])

        elif op == "STA":
            _, addr = instr
            self.ram.write(addr, self.reg[0])

        elif op == "STX":
            _, addr = instr
            self.ram.write(addr, self.reg[1])

        elif op == "ORA":
            _, addr = instr
            value = self.ram.read(addr)
            result = (self.reg[0] | value) & MASK
            self.reg[0] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "LEA":
            _, r, base, offset = instr
            self.check_reg(r)
            self.check_reg(base)
            result = (self.reg[base] + offset) & MASK
            self.reg[r] = result
            self.update_zn(result)

        # ---- Register Moves ----

        elif op == "MOV":
            _, src, dst = instr
            self.check_reg(src)
            self.check_reg(dst)
            value = self.reg[src] & MASK
            self.reg[dst] = value
            self.update_zn(value)

        elif op == "TXA":
            self.reg[0] = self.reg[1] & MASK
            self.update_zn(self.reg[0])

        elif op == "TXS":
            self.sp = self.reg[1] % self.ram.size()

        elif op == "BUFFER":
            _, a, c = instr
            self.check_reg(a)
            self.check_reg(c)
            result = self.reg[a] & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        # ---- Immediate Loads ----

        elif op == "LOADI":
            _, r, imm = instr
            self.check_reg(r)
            imm &= MASK
            self.reg[r] = imm
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(imm)

        # ---- Arithmetic (register) ----

        elif op == "ADD":
            _, a, b, c = instr
            self.check_reg(a)
            self.check_reg(b)
            self.check_reg(c)

            if self.flags["D"] == 1:
                carry = 0
                adjusted = 0
                for i in range(16):
                    nibble_a = (self.reg[a] >> (i * 4)) & 0xF
                    nibble_b = (self.reg[b] >> (i * 4)) & 0xF
                    digit = nibble_a + nibble_b + carry
                    if digit > 9:
                        digit += 6
                    carry = 1 if digit > 0xF else 0
                    digit &= 0xF
                    adjusted |= (digit << (i * 4))
                result = adjusted & MASK
                self.flags["C"] = carry
                self.flags["V"] = 0
            else:
                raw = self.reg[a] + self.reg[b]
                self.flags["C"] = int(raw > MASK)
                result = raw & MASK
                a_val = self.reg[a]
                b_val = self.reg[b]
                self.flags["V"] = int(
                    (~(a_val ^ b_val) & (a_val ^ result) & BIT63) != 0
                )

            self.reg[c] = result
            self.update_zn(result)

        elif op == "SUB":
            _, a, b, c = instr
            self.check_reg(a)
            self.check_reg(b)
            self.check_reg(c)

            if self.flags["D"] == 1:
                borrow = 0
                adjusted = 0
                for i in range(16):
                    nibble_a = (self.reg[a] >> (i * 4)) & 0xF
                    nibble_b = (self.reg[b] >> (i * 4)) & 0xF
                    digit = nibble_a - nibble_b - borrow
                    if digit < 0:
                        digit -= 6
                        borrow = 1
                    else:
                        borrow = 0
                    digit &= 0xF
                    adjusted |= (digit << (i * 4))
                result = adjusted & MASK
                self.flags["C"] = int(borrow == 0)
                self.flags["V"] = 0
            else:
                a_val = self.reg[a]
                b_val = self.reg[b]
                raw = a_val - b_val
                self.flags["C"] = int(raw >= 0)
                result = raw & MASK
                self.flags["V"] = int(
                    ((a_val ^ b_val) & (a_val ^ result) & BIT63) != 0
                )

            self.reg[c] = result
            self.update_zn(result)

        elif op == "MUL":
            _, a, b, c = instr
            self.check_reg(a)
            self.check_reg(b)
            self.check_reg(c)
            result = (self.reg[a] * self.reg[b]) & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "DIV":
            _, a, b, c = instr
            self.check_reg(a)
            self.check_reg(b)
            self.check_reg(c)
            if self.reg[b] == 0:
                raise RuntimeError("Division by zero")
            result = (self.reg[a] // self.reg[b]) & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "INC":
            _, r = instr
            self.check_reg(r)
            result = self.reg[r] + 1
            self.flags["C"] = int(result > MASK)
            result &= MASK
            self.reg[r] = result
            self.update_zn(result)

        elif op == "DEC":
            _, r = instr
            self.check_reg(r)
            result = self.reg[r] - 1
            self.flags["C"] = int(result >= 0)
            result &= MASK
            self.reg[r] = result
            self.update_zn(result)

        elif op == "A":   # alias for INC
            _, r = instr
            self.check_reg(r)
            result = self.reg[r] + 1
            self.flags["C"] = int(result > MASK)
            result &= MASK
            self.reg[r] = result
            self.update_zn(result)

        elif op == "B":   # alias for DEC
            _, r = instr
            self.check_reg(r)
            result = self.reg[r] - 1
            self.flags["C"] = int(result >= 0)
            result &= MASK
            self.reg[r] = result
            self.update_zn(result)

        elif op == "DEX":
            self.check_reg(1)
            result = self.reg[1] - 1
            self.flags["C"] = int(result >= 0)
            result &= MASK
            self.reg[1] = result
            self.update_zn(result)

        # ---- Immediate Arithmetic ----

        elif op == "ADDI":
            _, r, imm = instr
            self.check_reg(r)
            imm &= MASK
            result = self.reg[r] + imm
            self.flags["C"] = int(result > MASK)
            result &= MASK
            self.reg[r] = result
            self.update_zn(result)

        elif op == "SUBI":
            _, r, imm = instr
            self.check_reg(r)
            imm &= MASK
            result = self.reg[r] - imm
            self.flags["C"] = int(result >= 0)
            result &= MASK
            self.reg[r] = result
            self.update_zn(result)

        elif op == "ANDI":
            _, r, imm = instr
            self.check_reg(r)
            imm &= MASK
            result = self.reg[r] & imm
            self.reg[r] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "ORI":
            _, r, imm = instr
            self.check_reg(r)
            imm &= MASK
            result = self.reg[r] | imm
            self.reg[r] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "XORI":
            _, r, imm = instr
            self.check_reg(r)
            imm &= MASK
            result = self.reg[r] ^ imm
            self.reg[r] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "CMPI":
            _, r, imm = instr
            self.check_reg(r)
            imm &= MASK
            result = self.reg[r] - imm
            self.flags["C"] = int(result >= 0)
            result &= MASK
            self.update_zn(result)

        # ---- Logic (register) ----

        elif op == "AND":
            _, a, b, c = instr
            self.check_reg(a); self.check_reg(b); self.check_reg(c)
            result = (self.reg[a] & self.reg[b]) & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "OR":
            _, a, b, c = instr
            self.check_reg(a); self.check_reg(b); self.check_reg(c)
            result = (self.reg[a] | self.reg[b]) & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "XOR":
            _, a, b, c = instr
            self.check_reg(a); self.check_reg(b); self.check_reg(c)
            result = (self.reg[a] ^ self.reg[b]) & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "NOT":
            _, a, c = instr
            self.check_reg(a); self.check_reg(c)
            result = (~self.reg[a]) & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "NAND":
            _, a, b, c = instr
            self.check_reg(a); self.check_reg(b); self.check_reg(c)
            result = (~(self.reg[a] & self.reg[b])) & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "NOR":
            _, a, b, c = instr
            self.check_reg(a); self.check_reg(b); self.check_reg(c)
            result = (~(self.reg[a] | self.reg[b])) & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "XNOR":
            _, a, b, c = instr
            self.check_reg(a); self.check_reg(b); self.check_reg(c)
            result = (~(self.reg[a] ^ self.reg[b])) & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "IMPLY":
            _, a, b, c = instr
            self.check_reg(a); self.check_reg(b); self.check_reg(c)
            result = ((~self.reg[a]) | self.reg[b]) & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "NIMP":
            _, a, b, c = instr
            self.check_reg(a); self.check_reg(b); self.check_reg(c)
            result = (self.reg[a] & (~self.reg[b])) & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "IFF":
            _, a, b, c = instr
            self.check_reg(a); self.check_reg(b); self.check_reg(c)
            result = int(self.reg[a] == self.reg[b]) & MASK
            self.reg[c] = result
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        # ---- Compare / Test ----

        elif op == "CMP":
            _, a, b = instr
            self.check_reg(a); self.check_reg(b)
            a_val = self.reg[a]
            b_val = self.reg[b]
            raw = a_val - b_val
            self.flags["C"] = int(raw >= 0)
            result = raw & MASK
            self.flags["Z"] = int(result == 0)
            self.flags["N"] = int((result & BIT63) != 0)
            self.flags["V"] = int(
                ((a_val ^ b_val) & (a_val ^ result) & BIT63) != 0
            )

        elif op == "TEST":
            _, a, b = instr
            self.check_reg(a); self.check_reg(b)
            result = self.reg[a] & self.reg[b]
            self.flags["C"] = 0
            self.flags["V"] = 0
            self.update_zn(result)

        # ---- Shifts ----

        elif op == "SHL":
            _, r = instr
            self.check_reg(r)
            value = self.reg[r]
            self.flags["C"] = int((value & BIT63) != 0)
            result = (value << 1) & MASK
            self.reg[r] = result
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "SHR":
            _, r = instr
            self.check_reg(r)
            value = self.reg[r]
            self.flags["C"] = value & 1
            result = (value >> 1) & MASK
            self.reg[r] = result
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "SAR":
            _, r = instr
            self.check_reg(r)
            value = self.reg[r]
            self.flags["C"] = value & 1
            result = ((value >> 1) | (value & BIT63)) & MASK
            self.reg[r] = result
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "ASL":
            _, r = instr
            self.check_reg(r)
            value = self.reg[r]
            self.flags["C"] = int((value & BIT63) != 0)
            result = (value << 1) & MASK
            self.reg[r] = result
            self.flags["V"] = 0
            self.update_zn(result)

        elif op == "ROL":
            _, r = instr
            self.check_reg(r)
            value = self.reg[r]
            carry_in = self.flags["C"]
            self.flags["C"] = int((value & BIT63) != 0)
            result = ((value << 1) | carry_in) & MASK
            self.reg[r] = result
            self.update_zn(result)

        elif op == "ROR":
            _, r = instr
            self.check_reg(r)
            value = self.reg[r]
            carry_in = self.flags["C"]
            self.flags["C"] = value & 1
            result = ((value >> 1) | (carry_in << 63)) & MASK
            self.reg[r] = result
            self.update_zn(result)

        elif op == "SHLI":
            _, r, imm = instr
            self.check_reg(r)
            imm &= 0x3F
            if imm == 0:
                return
            value = self.reg[r]
            self.flags["C"] = (value >> (64 - imm)) & 1
            result = (value << imm) & MASK
            self.reg[r] = result
            self.update_zn(result)

        elif op == "SHRI":
            _, r, imm = instr
            self.check_reg(r)
            imm &= 0x3F
            if imm == 0:
                return
            value = self.reg[r]
            self.flags["C"] = (value >> (imm - 1)) & 1
            result = (value >> imm) & MASK
            self.reg[r] = result
            self.update_zn(result)

        # ---- Decimal Mode ----

        elif op == "STD":
            self.flags["D"] = 1

        elif op == "CLD":
            self.flags["D"] = 0

        # ---- CPUID ----

        elif op == "CPUID":
            self.reg[0] = 0x54494E595F435055  # "TINY_CPU"
            self.reg[1] = 64
            self.reg[2] = 4
            self.reg[3] = 1

        else:
            raise ValueError(f"Unknown opcode: {op}")