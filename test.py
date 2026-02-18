import cpu

ram = cpu.RAM(1024)      # 1024 words of 64-bit memory
exec = cpu.TinyCPU(ram)

program = [
    # Put 1 into R0
    ("A", 0),            # R0 = R0 + 1  (0 → 1)

    # Put 1 into R1
    ("A", 1),            # R1 = R1 + 1  (0 → 1)

    # Add R0 + R1 → R2
    ("ADD", 0, 1, 2),    # R2 = 1 + 1

    # Halt
    ("HLT",),
]

exec.run(program)

print("Registers:", exec.reg[:4])   # Just show first few
print("Flags:", exec.flags)