# CCEE 324 Computer Organization Project

**Design and Simulation of a Simplified Dual-Core Processor for Arithmetic and Logical Operations**  
Fall 2026

The Python simulator models two 8-bit cores with independent programs, program counters and register files. Both cores share 256 bytes of data memory and execute on a common simulated clock. The processor supports all 11 required instructions plus LOADI, NOT, SLT, SLTI, BEQ, BNE and J.

## Run the simulator

Use Python 3.10 or later and run these commands from this folder. The terminal demos and tests use the Python standard library.

```sh
python -m dualcore.demo
python -m dualcore.demo -b
python -m dualcore.demo "200 + 100" "3 - 5"
python -m unittest discover -s tests -v
```

The first demo shows separate register and PC state. It also shows core 0 storing 42 at address 100 and core 1 reading it on the next tick. The branch demo shows a loop, a shared-memory ready flag and an if/else. Use `python -m dualcore.demo -i` for interactive ALU expressions.

## Web visualizers

Install the shared dependency, then launch the classroom datapath visualizer.

```sh
python -m pip install -r requirements-visualizer.txt
python -m streamlit run datapath_visualizer.py
```

Open the local URL printed by Streamlit. Load the demo or enter separate assembly programs for the two cores, then step through their execution and inspect the datapath and shared memory.

The animated player is also included. Run `python -m streamlit run app.py` to use it. Choose a demonstration from the dropdown or open the sidebar to edit the programs and starting memory. Run its tests with `python -m unittest discover -s visualizer/tests -t . -v`.

## Submission files

| Deliverable | Where to find it |
| --- | --- |
| Final technical report and component designs | [Technical report](CCEE324%20Project%20Report.pdf) |
| Dual-core block diagram and single-core datapath | [Architecture](docs/ARCHITECTURE.md) |
| Instruction set and binary formats | [ISA specification](docs/ISA.md) |
| Simulator code and module guide | [dualcore](dualcore/README.md) |
| Simulator interfaces | [Interfaces](docs/INTERFACES.md) |
| Simulation output and test evidence | [Results](docs/RESULTS.md) |
| In-person presentation walkthrough | [Live demo script](docs/DEMO_SCRIPT.md) |
