# TinyCPU
![License](https://img.shields.io/badge/license-Apache%202.0-blue)
![Python](https://img.shields.io/badge/python-3.x-blue)

---

A 64-bit CPU simulator written in Python implementing **TinyISA**, a mixed register/stack instruction set architecture with interrupts, decimal mode (BCD), indexed addressing, and signed/unsigned branching.

Licensed under the Apache License 2.0.

---

## Overview

TinyISA is an educational CPU architecture designed to explore low-level concepts including:

- 64-bit arithmetic with proper masking  
- Signed and unsigned overflow detection  
- Flag-based control flow  
- Interrupt handling with flag preservation  
- Stack operations with configurable direction  
- Decimal (BCD) arithmetic mode  
- Indexed memory addressing  
- Immediate and register-based instructions  

The simulator is implemented entirely in Python and executes instructions represented as tuples.

---

## Architecture Summary

### Word Size
- 64-bit

### Registers
- 128 general-purpose registers

### Special Registers
- `PC` — Program Counter  
- `SP` — Stack Pointer  

### Flags

| Flag | Meaning |
|------|----------|
| Z | Zero |
| C | Carry |
| N | Negative (sign bit) |
| V | Overflow (signed) |
| D | Decimal mode (BCD arithmetic) |
| DF | Direction flag (stack growth direction) |

---

## Instruction Categories

### Control Flow
- `JMP`, `JMP_REL`
- `JE`, `JE_REL`, `JNE_REL`
- `JG`, `JL` (signed)
- `JA`, `JB`, `JAE`, `JBE` (unsigned)
- `CALL`, `RET`, `RET_N`
- `INT`, `IRET`
- `HLT`

### Arithmetic
- `ADD`, `SUB`
- `ADDI`, `SUBI`
- `MUL`, `DIV`
- `INC`, `DEC`
- Decimal mode via `STD` / `CLD`

### Logic
- `AND`, `OR`, `XOR`, `NOT`
- `NAND`, `NOR`, `XNOR`
- `IMPLY`, `NIMP`, `IFF`
- `TEST`

### Memory
- `LOAD`, `STORE`
- `LOAD_IND`, `STORE_IND`
- `LEA`

### Stack
- `PUSH`, `POP`
- `PUSHF`, `POPF`

### Shifts and Rotates
- `SHL`, `SHR`, `SAR`, `ASL`
- `SHLI`, `SHRI`
- `ROL`, `ROR`

---

## Example Program

```python
from cpu import RAM, TinyCPU

ram = RAM(1024)
cpu = TinyCPU(ram)

program = [
    ("LOADI", 0, 1),       # R0 = 1
    ("LOADI", 1, 1),       # R1 = 1
    ("ADD", 0, 1, 2),      # R2 = R0 + R1
    ("HLT",),
]

cpu.run(program)

print(cpu.reg[0:3])
print(cpu.flags)
```
### Output
```bash
[1, 1, 2]
{'Z': 0, 'C': 0, 'N': 0, 'V': 0, 'D': 0, 'DF': 0}
```
## Decimal Mode (BCD)

When the D flag is set using STD, arithmetic operations operate in BCD mode across all 16 nibbles of a 64-bit word.

Disable with:
```Code
CLD
```
## Design Goals

TinyISA was built to:

- Explore ISA design tradeoffs

- Demonstrate flag-based branching

- Combine register and stack concepts

- Maintain strict 64-bit masking discipline

- Serve as a learning and experimentation platform

This architecture is not intended to emulate a real-world CPU, but rather to provide a clear and extensible educational design.

## License

Apache License 2.0
See the LICENSE file for details.
