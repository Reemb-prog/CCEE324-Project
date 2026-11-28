
"""
CCEE 324 — Dual-Core Datapath Visualizer

Run from the project root:
    py -m streamlit run datapath_visualizer.py

Requires:
    py -m pip install streamlit

Uses the existing dualcore simulator.
"""

import html
import re

import streamlit as st
import streamlit.components.v1 as components

from dualcore.processor import DualCoreProcessor
from dualcore.isa import (
    ALU_OPS,
    decode,
    encode_r,
    encode_mem,
    encode_imm,
    encode_halt,
    encode_slti,
    encode_branch,
    encode_jump,
)
from dualcore.control import ControlUnit


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Dual-Core Datapath Lab",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

CORE_COLORS = ["#2563EB", "#8B5CF6"]

STAGES = [
    "Fetch",
    "Decode",
    "Register Read",
    "Execute / Address",
    "Shared Memory",
    "Writeback",
    "Full Path / Next PC",
]

# Split the 18 supported instructions between two complementary programs.
# Together, the two cores execute every instruction mnemonic at least once.
DEFAULT_CORE_0 = """# Core 0: arithmetic/bitwise operations; publish 42
LOADI R1, 25
LOADI R2, 17
ADD R3, R1, R2
SUB R4, R1, R2
AND R5, R1, R2
OR R5, R1, R2
XOR R5, R1, R2
NOR R5, R1, R2
SLL R5, R2, R0
SRL R5, R1, R0
STORE R3, 40
LOADI R6, 1
STORE R6, 42
HALT"""

DEFAULT_CORE_1 = """# Core 1: wait, branch, read 42 and calculate 47
LOAD R4, 42
BEQ R4, R0, -2
LOAD R5, 40
LOADI R1, 5
ADD R6, R5, R1
STORE R6, 41
NOT R7, R1
SLT R7, R1, R5
SLTI R7, R1, 20
BNE R1, R5, 0
J 12
LOADI R7, 98
HALT"""

DEFAULT_MEMORY = """40=0
41=0
42=0
43=0"""

# ============================================================
# 2. DASHBOARD CSS
# ============================================================

st.markdown(
    """
<style>

/* Main application */
.stApp {
    background: #F7F9FE;
    color: #172B4D;
}

.block-container {
    padding-top: 0.5rem !important;
    padding-bottom: 2rem !important;
    max-width: 2200px;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
}

h1, h2, h3 {
    color: #172B4D !important;
    letter-spacing: -0.02em;
}

/* Wider sidebar editor and compact panels */
[data-testid="stSidebar"] { min-width: 315px; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.45rem; }
[data-testid="stSidebar"] .stTextArea textarea { line-height: 1.4; }
/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #EFF4FF 0%,
        #F8F5FF 100%
    );
    border-right: 1px solid #DCE5F5;
}

[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #172B4D !important;
}

[data-testid="stSidebar"] .stTextArea textarea {
    background: #FFFFFF !important;
    color: #172B4D !important;
    border: 1px solid #CDD9ED !important;
    border-radius: 10px !important;
    font-family: Consolas, monospace;
    font-size: 12px;
    line-height: 1.5;
}

[data-testid="stSidebar"] .stTextArea textarea:focus {
    border-color: #2563EB !important;
    box-shadow: 0 0 0 2px #DBEAFE !important;
}

/* Buttons */
div.stButton > button {
    border-radius: 10px !important;
    min-height: 40px !important;
    font-weight: 650 !important;
    transition: all 0.2s ease;
}

div.stButton > button[kind="primary"] {
    background: #2563EB !important;
    border: 1px solid #2563EB !important;
    color: white !important;
}

div.stButton > button[kind="primary"]:hover {
    background: #1D4ED8 !important;
    border-color: #1D4ED8 !important;
}

div.stButton > button[kind="secondary"] {
    background: white !important;
    border: 1px solid #CBD7EC !important;
    color: #172B4D !important;
}

div.stButton > button[kind="secondary"]:hover {
    border-color: #8B5CF6 !important;
    color: #6D28D9 !important;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #DEE7F5;
    border-radius: 12px;
    padding: 11px 14px;
    box-shadow: 0 2px 9px rgba(25, 50, 100, 0.04);
}

[data-testid="stMetricLabel"] {
    color: #52647F !important;
}

[data-testid="stMetricValue"] {
    color: #172B4D !important;
    font-size: 25px !important;
    font-weight: 750 !important;
}

[data-testid="stSidebar"] [data-testid="stMetric"] {
    padding: 9px 10px !important;
}

[data-testid="stSidebar"] [data-testid="stMetricValue"] {
    font-size: 19px !important;
}

/* Main header */
.dashboard-header {
    background: linear-gradient(
        110deg,
        #E7F0FF 0%,
        #F0EBFF 100%
    );
    border: 1px solid #DAE3F8;
    border-radius: 15px;
    padding: 15px 22px;
    margin-bottom: 12px;
}

.dashboard-header h1 {
    font-size: 27px !important;
    font-weight: 800 !important;
    margin: 0 !important;
    line-height: 1.3 !important;
}

.dashboard-header p {
    color: #52647F;
    font-size: 12px;
    margin-top: 4px;
    margin-bottom: 0;
}

/* Sidebar sections */
.sidebar-heading {
    background: #FFFFFF;
    padding: 14px;
    border-radius: 12px;
    border: 1px solid #DEE6F4;
    margin-bottom: 12px;
}

.sidebar-heading h3 {
    margin: 0;
    font-size: 17px;
}

.sidebar-heading p {
    font-size: 12px;
    color: #71819B;
    margin-top: 5px;
    margin-bottom: 0;
}

.sidebar-section {
    font-size: 13px;
    font-weight: 800;
    color: #415574;
    margin-top: 15px;
    margin-bottom: 8px;
}

.core-label {
    font-size: 13px;
    font-weight: 750;
    margin-top: 8px;
    margin-bottom: 6px;
}

/* Stage information */
.stage-banner {
    background: #FFFFFF;
    border: 1px solid #DBE5F4;
    border-left: 4px solid #2563EB;
    border-radius: 10px;
    padding: 10px 14px;
    margin-bottom: 10px;
    color: #172B4D;
}

.small-note {
    font-size: 12px;
    color: #667792;
    line-height: 1.5;
}

/* Data tables */
div[data-testid="stDataFrame"] {
    border-radius: 11px;
    overflow: hidden;
}

[data-testid="stAlert"] {
    border-radius: 10px;
}

</style>
""",
    unsafe_allow_html=True,
)


# ============================================================
# 3. INSTRUCTION PARSER
# ============================================================

def parse_register(token):
    token = token.upper()

    if not re.fullmatch(r"R[0-7]", token):
        raise ValueError(
            f"Invalid register {token}. Use R0 to R7."
        )

    return int(token[1:])


def parse_number(token):
    try:
        if token.lower().startswith(("0x", "0b", "0o")):
            value = int(token, 0)
        else:
            value = int(token)
    except ValueError:
        raise ValueError(
            f"Invalid number: {token}"
        ) from None

    if not 0 <= value <= 255:
        raise ValueError(
            "Values and addresses must be between 0 and 255."
        )

    return value


def assemble(source):
    """Assemble all 18 ISA instructions with strict line-numbered errors."""
    words, labels = [], []
    for line_number, raw in enumerate(source.splitlines(), 1):
        clean = raw.split('#', 1)[0].strip()
        if not clean:
            continue
        parts = [part for part in re.split(r'[\s,]+', clean.upper()) if part]
        op, args = parts[0], parts[1:]
        try:
            if op in (*ALU_OPS, 'SLT') and len(args) == 3:
                word = encode_r(op, *(parse_register(x) for x in args))
            elif op == 'NOT' and len(args) == 2:
                word = encode_r(op, *(parse_register(x) for x in args))
            elif op in ('LOAD', 'STORE') and len(args) == 2:
                word = encode_mem(op, parse_register(args[0]), parse_number(args[1]))
            elif op == 'LOADI' and len(args) == 2:
                word = encode_imm(op, parse_register(args[0]), parse_number(args[1]))
            elif op == 'SLTI' and len(args) == 3:
                word = encode_slti(parse_register(args[0]), parse_register(args[1]), parse_number(args[2]))
            elif op in ('BEQ', 'BNE') and len(args) == 3:
                word = encode_branch(op, parse_register(args[0]), parse_register(args[1]), int(args[2], 0))
            elif op == 'J' and len(args) == 1:
                word = encode_jump(parse_number(args[0]))
            elif op == 'HALT' and not args:
                word = encode_halt()
            else:
                raise ValueError(f'Unsupported syntax: {clean}')
        except (ValueError, TypeError) as error:
            raise ValueError(f'Line {line_number}: {error}') from error
        words.append(word)
        labels.append(clean.upper())
    if not words:
        raise ValueError('Program cannot be empty.')
    if len(words) > 256:
        raise ValueError('Program cannot exceed 256 instructions.')
    if decode(words[-1]).mnemonic != 'HALT':
        if len(words) >= 256:
            raise ValueError('Add HALT within the 256-instruction limit.')
        words.append(encode_halt())
        labels.append('HALT  # AUTO')
    return words, labels

def parse_memory(source):
    memory_values = {}

    for line_number, raw in enumerate(
        source.splitlines(), 1
    ):
        clean = raw.split("#", 1)[0].strip()

        if not clean:
            continue

        if "=" not in clean:
            raise ValueError(
                f"Memory line {line_number}: "
                "Use address=value."
            )

        address, value = clean.split("=", 1)

        memory_values[
            parse_number(address.strip())
        ] = parse_number(value.strip())

    return memory_values


# ============================================================
# 4. PROCESSOR INITIALIZATION
# ============================================================

def create_processor(program0, program1, memory_text):
    words0, labels0 = assemble(program0)
    words1, labels1 = assemble(program1)

    initial_memory = parse_memory(memory_text)

    cpu = DualCoreProcessor(words0, words1)

    for address, value in initial_memory.items():
        cpu.memory.write(address, value)

    return {
        "cpu": cpu,
        "labels": [labels0, labels1],
        "history": [],
        "initial_memory": initial_memory,
    }


def capture_state(cpu):
    return {
        "regs": [
            core.registers.snapshot()
            for core in cpu.cores
        ],
        "pcs": [
            core.pc
            for core in cpu.cores
        ],
        "halted": [
            core.halted
            for core in cpu.cores
        ],
        "memory": cpu.memory.snapshot(),
    }


def execute_tick(state):
    cpu = state["cpu"]

    if all(core.halted for core in cpu.cores):
        return

    before = capture_state(cpu)

    # Execute using the actual dual-core processor.
    events = cpu.tick()

    after = capture_state(cpu)

    state["history"].append({
        "cycle": cpu.cycles,
        "before": before,
        "after": after,
        "events": events,
    })


# ============================================================
# 5. INSTRUCTION PATHS AND CONTROL SIGNALS
# ============================================================

def instruction_path(mnemonic):
    if mnemonic in (*ALU_OPS, 'SLT', 'SLTI', 'NOT'):
        return ['pc', 'im', 'cu', 'rf', 'alu', 'wb', 'next']
    if mnemonic == 'LOAD':
        return ['pc', 'im', 'cu', 'mem', 'wb', 'next']
    if mnemonic == 'STORE':
        return ['pc', 'im', 'cu', 'rf', 'mem', 'next']
    if mnemonic == 'LOADI':
        return ['pc', 'im', 'cu', 'wb', 'next']
    if mnemonic in ('BEQ', 'BNE'):
        return ['pc', 'im', 'cu', 'rf', 'alu', 'next']
    if mnemonic == 'J':
        return ['pc', 'im', 'cu', 'next']
    return ['pc', 'im', 'cu', 'halt']

def format_signal(value):
    if value is None:
        return "X"

    return str(int(value))


def get_control_signals(word):
    decoded = decode(word)
    signals = ControlUnit().signals(decoded)

    return {
        "RegDst": format_signal(signals.reg_dst),
        "ALUSrc": format_signal(signals.alu_src),
        "MemtoReg": format_signal(signals.mem_to_reg),
        "ImmToReg": format_signal(getattr(signals, "imm_to_reg", None)),
        "RegWrite": format_signal(signals.reg_write),
        "MemRead": format_signal(signals.mem_read),
        "MemWrite": format_signal(signals.mem_write),
        "Branch": format_signal(signals.branch),
        "BranchNe": format_signal(signals.branch_ne),
        "Jump": format_signal(signals.jump),
        "ALUOp": signals.alu_op or "X",
    }


def instruction_fields(word):
    d = decode(word)

    if d.mnemonic in (*ALU_OPS, "SLT"):
        return [
            f"OP {d.opcode:04b}",
            f"Rd {d.rd:03b}",
            f"Rs {d.rs:03b}",
            f"Rt {d.rt:03b}",
            "000",
        ]

    if d.mnemonic in ("LOAD", "STORE"):
        reg = (
            d.rd if d.mnemonic == "LOAD"
            else d.rs
        )

        return [
            f"OP {d.opcode:04b}",
            f"Reg {reg:03b}",
            f"Address {d.address:08b}",
            "0",
        ]

    if d.mnemonic == "LOADI":
        return [
            f"OP {d.opcode:04b}",
            f"Rd {d.rd:03b}",
            f"Imm {d.immediate:08b}",
            "0",
        ]

    if d.mnemonic == "NOT":
        return [
            f"OP {d.opcode:04b}",
            f"Rd {d.rd:03b}",
            f"Rs {d.rs:03b}",
            "000000",
        ]

    if d.mnemonic == "SLTI":
        return ["OP 1110", f"Rd {d.rd:03b}", f"Rs {d.rs:03b}", f"Imm {d.immediate:06b}"]
    if d.mnemonic in ("BEQ", "BNE"):
        kind = "01" if d.mnemonic == "BEQ" else "10"
        return ["OP 1100", f"Kind {kind}", f"Rs {d.rs:03b}", f"Rt {d.rt:03b}", f"Offset {d.offset & 15:04b}"]
    if d.mnemonic == "J":
        return ["OP 1100", "Kind 11", "Unused 00", f"Target {d.address:08b}"]
    return [f"OP {d.opcode:04b}", "000000000000"]


# ============================================================
# 6. DATAPATH SVG DIAGRAM
# ============================================================

def draw_core(core_index, mnemonic, phase, subtitle, idle=False):
    color = CORE_COLORS[core_index]

    positions = {
        "pc": (62, 80),
        "im": (178, 80),
        "cu": (294, 80),
        "rf": (414, 80),
        "alu": (532, 80),
        "wb": (650, 80),
        "mem": (532, 207),
        "next": (650, 207),
        "halt": (414, 207),
    }

    labels = {
        "pc": ("PC", "program index"),
        "im": ("INSTR. MEM", "16-bit fetch"),
        "cu": ("DECODER", "control signals"),
        "rf": ("REGISTERS", "8 × 8-bit"),
        "alu": ("ALU", "8-bit result"),
        "wb": ("WRITEBACK", "result select"),
        "mem": ("DATA PORT", "shared memory"),
        "next": ("NEXT PC", "+1 / branch / jump"),
        "halt": ("HALT", "stop core"),
    }

    route = [] if idle else instruction_path(mnemonic)

    edges = [
        ("pc", "im"),
        ("im", "cu"),
        ("cu", "rf"),
        ("rf", "alu"),
        ("alu", "wb"),
        ("cu", "mem"),
        ("rf", "mem"),
        ("mem", "wb"),
        ("cu", "wb"),
        ("wb", "next"),
        ("mem", "next"),
        ("cu", "halt"),
        ("cu", "next"),
        ("alu", "next"),
    ]

    active_edges = set(zip(route, route[1:]))

    phase_map = {
        "pc": 0,
        "im": 0,
        "cu": 1,
        "rf": 2,
        "alu": 3,
        "mem": 4,
        "wb": 5,
        "next": 6,
        "halt": 6,
    }

    output = [
        '<svg width="100%" height="100%" viewBox="0 0 715 255" preserveAspectRatio="xMidYMin meet" '
        'xmlns="http://www.w3.org/2000/svg">',
        f'<defs><marker id="arrow{core_index}" '
        'markerWidth="7" markerHeight="7" '
        'refX="6" refY="3" orient="auto">'
        f'<path d="M0 0 L6 3 L0 6" fill="{color}"/>'
        '</marker></defs>',
        '<rect x="2" y="2" width="711" height="250" '
        'rx="18" fill="#FFFFFF" stroke="#DEE6F4"/>',
        f'<text x="25" y="27" fill="{color}" '
        'font-size="17" font-family="Arial" '
        f'font-weight="bold">CORE {core_index}</text>',
        '<text x="690" y="27" fill="#52647F" '
        'font-size="13" text-anchor="end" '
        f'font-family="Arial">{html.escape(subtitle)}</text>',
    ]

    # Draw connections behind the components.
    for start, end in edges:
        x1, y1 = positions[start]
        x2, y2 = positions[end]

        if y1 == y2:
            segment = (
                f"M {x1 + 48} {y1} "
                f"L {x2 - 48} {y2}"
            )
        else:
            start_y = y1 + (29 if y2 > y1 else -29)
            end_y = y2 - (29 if y2 > y1 else -29)
            middle_y = (start_y + end_y) / 2

            segment = (
                f"M {x1} {start_y} "
                f"L {x1} {middle_y} "
                f"L {x2} {middle_y} "
                f"L {x2} {end_y}"
            )

        used = (start, end) in active_edges

        reached = (
            used
            and phase >= max(
                phase_map[start],
                phase_map[end],
            )
        )

        if reached:
            stroke = color
            width = 3
            opacity = 1
        elif used:
            stroke = "#92A8CD"
            width = 2
            opacity = 0.85
        else:
            stroke = "#D8E1EF"
            width = 1.3
            opacity = 0.65

        arrow = (
            f'marker-end="url(#arrow{core_index})"'
            if reached else ""
        )

        output.append(
            f'<path d="{segment}" fill="none" '
            f'stroke="{stroke}" stroke-width="{width}" '
            f'opacity="{opacity}" {arrow}/>'
        )

    # Draw individual datapath components.
    for key, (x, y) in positions.items():
        reached = (
            key in route
            and phase >= phase_map[key]
        )

        current = (
            key in route
            and phase == phase_map[key]
        )

        background = "#EAF1FF" if reached else "#F8FAFD"
        border = color if reached else "#C7D4E8"
        text_color = "#172B4D" if reached else "#65758E"

        output.append(
            f'<rect x="{x - 49}" y="{y - 27}" '
            'width="98" height="54" rx="10" '
            f'fill="{background}" stroke="{border}" '
            f'stroke-width="{3 if current else 1.5}"/>'
        )

        title, description = labels[key]

        output.append(
            f'<text x="{x}" y="{y - 3}" '
            'text-anchor="middle" '
            f'fill="{text_color}" '
            'font-size="12" font-weight="bold" '
            f'font-family="Arial">{title}</text>'
        )

        output.append(
            f'<text x="{x}" y="{y + 14}" '
            'text-anchor="middle" fill="#7184A0" '
            'font-size="10" font-family="Arial">'
            f'{description}</text>'
        )

    output.append(
        '<text x="28" y="246" '
        'font-size="11" fill="#7184A0" '
        'font-family="Arial">'
        f'{html.escape(mnemonic)} instruction path'
        '</text>'
    )

    output.append("</svg>")

    return "".join(output)


# ============================================================
# 7. STEP-BY-STEP EXPLANATION
# ============================================================

def explain_instruction(event, before, after, core_index, phase):
    mnemonic = event.get("mnemonic")

    if mnemonic is None:
        return (
            "This core had already halted. "
            "Its PC and registers remain unchanged."
        )

    d = decode(event["word"])
    registers = before["regs"][core_index]
    pc = event["pc"]

    if phase == 0:
        return (
            f"FETCH: Read instruction at PC={pc}. "
            f"Machine word = 0x{event['word']:04X} "
            f"({event['word']:016b})."
        )

    if phase == 1:
        return (
            f"DECODE: Opcode {d.opcode:04b} "
            f"represents {mnemonic}. "
            "The control unit generates the required signals."
        )

    if phase == 2:
        if mnemonic in (*ALU_OPS, "SLT"):
            return (
                f"REGISTER READ: Read R{d.rs} = "
                f"{registers[d.rs]} and R{d.rt} = "
                f"{registers[d.rt]}. "
                f"Destination = R{d.rd}."
            )

        if mnemonic == "NOT":
            return (
                f"REGISTER READ: Read R{d.rs} = "
                f"{registers[d.rs]}. "
                "The ALU will invert its bits."
            )

        if mnemonic == "STORE":
            return (
                f"REGISTER READ: Read R{d.rs} = "
                f"{registers[d.rs]} to store in shared memory."
            )

        if mnemonic == "LOAD":
            return (
                f"LOAD selects R{d.rd} as the destination. "
                "The address is encoded in the instruction."
            )

        if mnemonic == "LOADI":
            return (
                f"Immediate value = {d.immediate}. "
                "No register operand is required."
            )

        if mnemonic == 'SLTI':
            return f"REGISTER READ: R{d.rs} = {registers[d.rs]}; compare against {d.immediate}."
        if mnemonic in ('BEQ', 'BNE'):
            return f"REGISTER READ: Compare R{d.rs} = {registers[d.rs]} with R{d.rt} = {registers[d.rt]}."
        if mnemonic == 'J':
            return f"JUMP: Absolute target instruction PC = {d.address}."
        return "HALT requires no operands."

    if phase == 3:
        if mnemonic in (*ALU_OPS, "SLT"):
            return (
                f"EXECUTE: ALU performs {mnemonic} "
                f"on {registers[d.rs]} and "
                f"{registers[d.rt]}. "
                f"Result = {event['result']}."
            )

        if mnemonic == "NOT":
            return (
                f"EXECUTE: NOT({registers[d.rs]}) "
                f"produces {event['result']}."
            )

        if mnemonic in ("LOAD", "STORE"):
            return (
                f"ADDRESS: Access absolute memory "
                f"address {d.address}. "
                "No ALU address calculation is required."
            )

        if mnemonic == 'SLTI':
            return f"EXECUTE: {registers[d.rs]} < {d.immediate} gives {event.get('result')}."
        if mnemonic in ('BEQ', 'BNE'):
            return f"COMPARE: {registers[d.rs]} vs {registers[d.rt]}; branch {'taken' if event.get('taken') else 'not taken'}."
        if mnemonic == 'J':
            return f"JUMP: Unconditionally select PC {d.address}."
        return "No ALU calculation is required."

    if phase == 4:
        if mnemonic == "LOAD":
            value = before["memory"][d.address]

            return (
                f"MEMORY READ: Shared memory "
                f"at address {d.address} contains {value} "
                "at the start of the tick."
            )

        if mnemonic == "STORE":
            return (
                f"MEMORY WRITE: Write R{d.rs} = "
                f"{registers[d.rs]} to address {d.address}. "
                "The write commits at tick end."
            )

        return (
            "This instruction does not access "
            "shared data memory."
        )

    if phase == 5:
        if "result" in event:
            if mnemonic == "LOAD":
                source = "memory"
            elif mnemonic == "LOADI":
                source = "immediate"
            else:
                source = "ALU"

            return (
                f"WRITEBACK: Write {source} result "
                f"{event['result']} into R{d.rd}. "
                "Only this core's register file is modified."
            )

        return (
            "WRITEBACK: No destination register "
            "is updated."
        )

    if mnemonic == "HALT":
        return (
            f"NEXT PC: Core halts. "
            f"PC remains {pc}."
        )

    if mnemonic in ('BEQ', 'BNE', 'J'):
        return f"NEXT PC: {mnemonic}; PC {pc} → {after['pcs'][core_index]}."
    return (
        f"NEXT PC: Advance PC from {pc} "
        f"to {after['pcs'][core_index]}. "
        "The next instruction is ready."
    )


# The memory editor is intentionally on the MAIN page, not in the sidebar.
with st.expander("Shared memory setup · initial values", expanded=False):
    st.caption("Enter address=value pairs (0–255). Press 'Load / Reset Programs' in the sidebar to apply changes.")
    memory_source = st.text_area(
        "Initial Shared Memory (address=value)",
        value=DEFAULT_MEMORY,
        height=92,
        key="memory_source",
    )

# ============================================================
# 8. SIDEBAR — PROGRAM EDITOR
# ============================================================

with st.sidebar:
    st.markdown(
        """
<div class="sidebar-heading">
    <h3>⚙️ Control Panel</h3>
    <p>Edit programs • Execute • Observe</p>
</div>
""",
        unsafe_allow_html=True,
    )

    with st.expander("1. Program Setup", expanded=False):
        st.markdown(
            '<div class="core-label" style="color:#2563EB">'
            '● Core 0 Program</div>',
            unsafe_allow_html=True,
        )

        source0 = st.text_area(
            "Core 0 instructions",
            value=DEFAULT_CORE_0,
            height=205,
            key="source0",
            label_visibility="collapsed",
        )

        st.markdown(
            '<div class="core-label" style="color:#8B5CF6">'
            '● Core 1 Program</div>',
            unsafe_allow_html=True,
        )

        source1 = st.text_area(
            "Core 1 instructions",
            value=DEFAULT_CORE_1,
            height=205,
            key="source1",
            label_visibility="collapsed",
        )

        reset_clicked = st.button(
            "↻ Load / Reset Programs",
            width="stretch",
            type="primary",
        )

    # Initialize or reset processor before creating
    # the other sidebar controls.
    if "lab_state" not in st.session_state or reset_clicked:
        try:
            st.session_state.lab_state = create_processor(
                source0,
                source1,
                memory_source,
            )

            st.session_state.selected_phase = 6
            st.session_state.load_error = ""

            if "cycle_view" in st.session_state:
                del st.session_state["cycle_view"]

        except ValueError as error:
            st.session_state.load_error = str(error)

    if st.session_state.get("load_error"):
        st.error(st.session_state.load_error)
        st.stop()

    state = st.session_state.lab_state
    cpu = state["cpu"]

    # ========================================================
    # 9. SIDEBAR — EXECUTION CONTROLS
    # ========================================================

    with st.container(border=True):
        st.markdown("#### 2. Execution Controls")

        completed = all(
            core.halted for core in cpu.cores
        )

        if st.button(
            "▶ Execute ONE Clock Tick",
            width="stretch",
            type="primary",
            disabled=completed,
            key="execute_tick_button",
        ):
            try:
                execute_tick(state)

                st.session_state.selected_phase = 6
                st.session_state.cycle_view = len(
                    state["history"]
                )

                st.rerun()

            except (ValueError, RuntimeError) as error:
                st.error(str(error))

        if st.button(
            "⏩ Run to HALT",
            width="stretch",
            disabled=completed,
            key="run_to_halt_button",
        ):
            try:
                for _ in range(500):
                    if all(
                        core.halted for core in cpu.cores
                    ):
                        break

                    execute_tick(state)

                st.session_state.selected_phase = 6
                st.session_state.cycle_view = len(
                    state["history"]
                )

                st.rerun()

            except (ValueError, RuntimeError) as error:
                st.error(str(error))

        if completed:
            st.success("Both cores have halted.")

    # Keep the most recent completed tick in view; no extra sidebar controls.
    record = state["history"][-1] if state["history"] else None
    phase = 6  # Full instruction path shown directly, without an inspection slider.

    # ========================================================
    # 11. SIDEBAR — PROCESSOR STATUS
    # ========================================================

    with st.expander("3. Processor Status", expanded=True):
        a, b = st.columns(2)

        with a:
            st.metric(
                "Clock Ticks",
                cpu.cycles,
            )

        with b:
            st.metric(
                "Active Cores",
                sum(
                    not core.halted
                    for core in cpu.cores
                ),
            )

        c, d = st.columns(2)

        with c:
            st.metric(
                "Core 0",
                "HALTED" if cpu.cores[0].halted
                else f"PC {cpu.cores[0].pc}",
            )

        with d:
            st.metric(
                "Core 1",
                "HALTED" if cpu.cores[1].halted
                else f"PC {cpu.cores[1].pc}",
            )

    # ========================================================
    # 12. SIDEBAR — INSTRUCTION GUIDE
    # ========================================================

    with st.expander("📖 Instruction Syntax"):
        st.code("""ADD R3, R1, R2
SUB R3, R1, R2
AND R3, R1, R2
OR R3, R1, R2
XOR R3, R1, R2
NOR R3, R1, R2
SLL R3, R1, R2
SRL R3, R1, R2
NOT R3, R1
SLT R3, R1, R2
SLTI R3, R1, 20
LOAD R3, 40
STORE R3, 40
LOADI R1, 25
BEQ R1, R2, -2
BNE R1, R2, 1
J 0
HALT""", language="text")
        st.caption("BEQ/BNE offset: -8..7; SLTI immediate: 0..63; J target: 0..255. R0 always reads as 0.")

        st.caption(
            "Registers: R0–R7. "
            "Values: 0–255."
        )


# ============================================================
# 13. MAIN DATAPATH VISUALIZATION
# Keep both cores side by side; show the entire instruction path.
visible_cores = [0, 1]
record = state["history"][-1] if state["history"] else None
phase = 6
columns = st.columns(2, gap="small")

for i, column in zip(visible_cores, columns):
    with column:
        core = cpu.cores[i]

        if record:
            event = record["events"][i]
            before = record["before"]
            after = record["after"]

            mnemonic = event.get("mnemonic")

            subtitle = (
                f"Tick {record['cycle']} "
                f"• PC {event['pc']} "
                f"• {mnemonic or 'Halted'}"
            )

        else:
            if core.halted:
                mnemonic = "HALT"
            elif core.pc < len(core.program):
                mnemonic = decode(
                    core.program[core.pc]
                ).mnemonic
            else:
                mnemonic = "HALT"

            subtitle = (
                f"Next PC {core.pc} • {mnemonic}"
            )

        svg = draw_core(
            core_index=i,
            mnemonic=mnemonic or "HALT",
            phase=phase,
            subtitle=subtitle,
            idle=(
                record is not None
                and mnemonic is None
            ),
        )

        components.html(
            "<html><body style='margin:0;"
            "background:transparent'>"
            + svg
            + "</body></html>",
            height=252,
        )

        if record:
            st.markdown(
                f"**{'🔵' if i == 0 else '🟣'} "
                f"Core {i}: {mnemonic or 'Already Halted'}**"
            )

            st.caption(explain_instruction(event, before, after, i, phase))
        else:
            st.caption(
                f"Core {i} is ready to execute."
            )


# Classroom-friendly live snapshot of the demo's shared memory addresses.
st.markdown("#### Shared memory · live values")
current_memory = cpu.memory.snapshot()
mem_cols = st.columns(4, gap="small")
for col, address, label in zip(
    mem_cols,
    (40, 41, 42, 43),
    ("Core 0 result", "Core 1 result", "Ready flag", "Received value"),
):
    with col:
        st.metric(f"[{address}] {label}", current_memory[address])

# ============================================================
# 15. SHARED MEMORY ACTIVITY
# ============================================================

st.markdown("### 🔗 Shared Memory Activity")

if record:
    memory_before = record["before"]["memory"]
    memory_after = record["after"]["memory"]

    changes = [
        (
            address,
            memory_before[address],
            memory_after[address],
        )
        for address in range(256)
        if memory_before[address] != memory_after[address]
    ]

    accesses = []

    for i, event in enumerate(record["events"]):
        if "address" in event:
            operation = (
                "STORE" if "stored" in event
                else "LOAD"
            )

            value = event.get(
                "stored",
                event.get("result"),
            )

            accesses.append(
                f"Core {i}: {operation} "
                f"Memory[{event['address']}] = {value}"
            )

    if accesses:
        for activity in accesses:
            st.write("• " + activity)
    else:
        st.caption(
            "Neither core accessed shared memory "
            "during this tick."
        )

    if changes:
        message = ", ".join(
            f"Memory[{address}]: {old} → {new}"
            for address, old, new in changes
        )

        st.success(
            "Committed memory changes: " + message
        )
    else:
        st.caption(
            "No net change to shared memory."
        )

    writes = [
        event
        for event in record["events"]
        if "stored" in event
    ]

    if (
        len(writes) == 2
        and writes[0]["address"] == writes[1]["address"]
    ):
        st.warning(
            "Both cores wrote to the same address. "
            "Core 1's write takes priority."
        )

else:
    st.caption(
        "Memory activity appears after executing "
        "an instruction."
    )


# ============================================================
# 16. REGISTERS AND INSTRUCTION TABLES
# ============================================================

with st.expander(
    "🧾 Registers & Program Instructions",
    expanded=False,
):
    register_columns = st.columns(2)

    for i, column in enumerate(register_columns):
        with column:
            core = cpu.cores[i]

            if record:
                registers = record["after"]["regs"][i]
            else:
                registers = core.registers.snapshot()

            st.markdown(
                f"### {'🔵' if i == 0 else '🟣'} Core {i}"
            )

            register_rows = []

            for register_index, value in enumerate(registers):
                register_rows.append({
                    "Register": f"R{register_index}",
                    "Decimal": value,
                    "Binary": f"{value:08b}",
                    "Hex": f"0x{value:02X}",
                })

            st.markdown("**Private Registers**")

            st.dataframe(
                register_rows,
                hide_index=True,
                width="stretch",
            )

            if record:
                active_pc = record["events"][i]["pc"]
            else:
                active_pc = core.pc

            program_rows = []

            for pc, instruction in enumerate(
                state["labels"][i]
            ):
                program_rows.append({
                    "PC": pc,
                    "Instruction": instruction,
                    "Machine Word": (
                        f"0x{core.program[pc]:04X}"
                    ),
                    "Current": (
                        "◀" if pc == active_pc else ""
                    ),
                })

            st.markdown("**Instruction Memory**")

            st.dataframe(
                program_rows,
                hide_index=True,
                width="stretch",
            )


# ============================================================
# 17. CONTROL SIGNALS AND INSTRUCTION ENCODING
# ============================================================

if record:
    with st.expander(
        "🎛️ Decoder & Control Signals",
        expanded=False,
    ):
        decoder_columns = st.columns(2)

        for i, column in enumerate(decoder_columns):
            with column:
                event = record["events"][i]

                if "word" not in event:
                    st.caption(
                        f"Core {i} was already halted."
                    )
                    continue

                word = event["word"]

                st.markdown(
                    f"**Core {i}: 0x{word:04X}**"
                )

                st.code(
                    f"{word:016b}",
                    language="text",
                )

                st.code(
                    " | ".join(
                        instruction_fields(word)
                    ),
                    language="text",
                )

                signal_rows = [
                    {
                        "Control Signal": name,
                        "Value": value,
                    }
                    for name, value
                    in get_control_signals(word).items()
                ]

                signals_markup = "".join(
                    '<div style="border:1px solid #DCE5F5;background:#F7F9FF;'
                    'border-radius:9px;padding:7px 10px;display:flex;'
                    'justify-content:space-between;align-items:center">'
                    f'<span style="font-size:12px;color:#52647F">{html.escape(str(item["Control Signal"]))}</span>'
                    f'<b style="font-size:13px;color:{"#15803D" if item["Value"] == "1" else "#2563EB" if item["Value"] == "0" else "#64748B"}">{html.escape(str(item["Value"]))}</b>'
                    '</div>'
                    for item in signal_rows
                )
                st.markdown(
                    '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px">'
                    + signals_markup + '</div>', unsafe_allow_html=True
                )


# ============================================================
# 18. SHARED MEMORY INSPECTOR
# ============================================================

with st.expander(
    "🧠 Shared Memory Inspector",
    expanded=False,
):
    addresses = sorted(
        set(
            [0, 1, 2, 16, 17, 18, 40, 41]
            + list(state["initial_memory"])
            + [
                event["address"]
                for history_record in state["history"]
                for event in history_record["events"]
                if "address" in event
            ]
        )
    )

    if record:
        memory_after = record["after"]["memory"]
        memory_before = record["before"]["memory"]
    else:
        memory_after = cpu.memory.snapshot()
        memory_before = memory_after

    memory_rows = []

    for address in addresses:
        memory_rows.append({
            "Address": address,
            "Before Tick": memory_before[address],
            "After Tick": memory_after[address],
            "Binary": f"{memory_after[address]:08b}",
            "Hex": f"0x{memory_after[address]:02X}",
        })

    st.dataframe(
        memory_rows,
        hide_index=True,
        width="stretch",
    )


# ============================================================
# 19. EXECUTION HISTORY
# ============================================================

with st.expander(
    "📜 Execution History",
    expanded=False,
):
    history_rows = []

    for history_record in state["history"]:
        for i, event in enumerate(
            history_record["events"]
        ):
            history_rows.append({
                "Clock": history_record["cycle"],
                "Core": i,
                "PC": event.get("pc"),
                "Instruction": (
                    event.get("mnemonic") or "HALTED"
                ),
                "Result": event.get("result", "—"),
                "Memory Address": event.get(
                    "address", "—"
                ),
                "Stored": event.get("stored", "—"),
            })

    if history_rows:
        st.dataframe(
            history_rows,
            hide_index=True,
            width="stretch",
        )
    else:
        st.caption(
            "No clock cycles executed yet."
        )


# ============================================================
# 20. DATAPATH HELP REMOVED AS REQUESTED

st.caption(
    "CCEE 324 • Interactive Dual-Core Datapath Lab"
)

# End of visualizer.
