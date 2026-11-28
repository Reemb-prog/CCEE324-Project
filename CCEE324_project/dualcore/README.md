# Processor simulator

Each core has its own program, program counter and eight 8-bit registers. Instructions are 16 bits wide. Both cores read shared memory as it was at the start of the tick. Stores commit at the end of the tick in core order, so core 1 wins when both write to the same address in one tick.

| File | Responsibility |
| --- | --- |
| `isa.py` | Instruction encoders and strict 16-bit decoder |
| `registers.py` | Storage for one core's eight registers |
| `control.py` | Control signals for each decoded instruction |
| `alu.py` | Arithmetic, logic, shifts and unsigned comparison |
| `memory.py` | 256-byte data memory and per-tick access |
| `core.py` | Fetch, decode, execute, memory access, writeback and PC updates |
| `processor.py` | Two cores, the simulated clock and shared-memory commits |
| `demo.py` | Shared-memory and branching demos, plus interactive ALU examples |

From the [submission root](../README.md), run `python -m dualcore.demo` for the shared-memory demo, `python -m dualcore.demo -b` for branching and `python -m unittest discover -s tests -v` for the simulator tests.

See the [instruction set](../docs/ISA.md), [simulator interfaces](../docs/INTERFACES.md) and [architecture diagrams](../docs/ARCHITECTURE.md).
