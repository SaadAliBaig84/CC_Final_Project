import re
from dataclasses import dataclass
from typing import List, Dict, Any

from ir import IRProgram
from vm import Instruction


# Slightly relaxed identifier pattern so it likes x$1 etc.
IDENT = r"[A-Za-z_][A-Za-z0-9_\$]*"

ASSIGN_RE = re.compile(rf"^({IDENT}|t\d+)\s*=\s*(.+)$")
BIN_RE = re.compile(rf"^({IDENT}|t\d+)\s*=\s*(.+)\s*([+\-*/%]|==|!=|<=|>=|<|>|\&\&|\|\|)\s*(.+)$")
UN_RE = re.compile(rf"^({IDENT}|t\d+)\s*=\s*([!\-])\s*(.+)$")

LABEL_RE = re.compile(rf"^({IDENT}):\s*$")
GOTO_RE = re.compile(rf"^goto\s+({IDENT})$")
IFFALSE_RE = re.compile(rf"^ifFalse\s+(.+)\s+goto\s+({IDENT})$")
PRINT_RE = re.compile(rf"^print\s+(.+)$")


def is_number(s: str) -> bool:
    return re.fullmatch(r"\d+(\.\d+)?", s.strip()) is not None

def parse_number(s: str):
    s = s.strip()
    return float(s) if "." in s else int(s)

def is_bool(s: str) -> bool:
    return s.strip() in ("true", "false")

def parse_bool(s: str) -> bool:
    return s.strip() == "true"

def is_string(s: str) -> bool:
    s = s.strip()
    return len(s) >= 2 and s[0] == '"' and s[-1] == '"'

def parse_string(s: str) -> str:
    return s.strip()[1:-1]


class CodeGen:
    def __init__(self):
        self.instructions: List[Instruction] = []
        self.labels_to_ip: Dict[str, int] = {}
        self.fixups: List[tuple] = []  # (index, label, kind)

    def emit(self, op: str, arg: Any = None):
        self.instructions.append(Instruction(op, arg))

    def compile(self, ir: IRProgram) -> List[Instruction]:
        # First pass: emit instructions, record label positions & jump fixups
        for line in ir.lines:
            s = line.strip()
            if not s:
                continue

            m = LABEL_RE.match(s)
            if m:
                label = m.group(1)
                self.labels_to_ip[label] = len(self.instructions)
                continue

            m = GOTO_RE.match(s)
            if m:
                label = m.group(1)
                idx = len(self.instructions)
                self.emit("JMP", None)
                self.fixups.append((idx, label, "JMP"))
                continue

            m = IFFALSE_RE.match(s)
            if m:
                cond_expr = m.group(1).strip()
                label = m.group(2)

                self.emit_expr(cond_expr)
                idx = len(self.instructions)
                self.emit("JMP_FALSE", None)
                self.fixups.append((idx, label, "JMP_FALSE"))
                continue

            m = PRINT_RE.match(s)
            if m:
                expr = m.group(1).strip()
                self.emit_expr(expr)
                self.emit("PRINT")
                continue

            # assignment with binary op
            m = BIN_RE.match(s)
            if m:
                lhs, left, op, right = m.group(1), m.group(2), m.group(3), m.group(4)
                self.emit_expr(left.strip())
                self.emit_expr(right.strip())
                self.emit("BIN", op)
                self.emit("STORE", lhs)
                continue

            # assignment with unary op
            m = UN_RE.match(s)
            if m:
                lhs, op, rhs = m.group(1), m.group(2), m.group(3)
                self.emit_expr(rhs.strip())
                self.emit("UNARY", op)
                self.emit("STORE", lhs)
                continue

            # simple assignment
            m = ASSIGN_RE.match(s)
            if m:
                lhs, rhs = m.group(1), m.group(2).strip()
                self.emit_expr(rhs)
                self.emit("STORE", lhs)
                continue

            raise RuntimeError(f"CodeGen: can't understand IR line: {s}")

        # Second pass: resolve jumps
        for idx, label, kind in self.fixups:
            if label not in self.labels_to_ip:
                raise RuntimeError(f"CodeGen: unknown label '{label}'")
            target = self.labels_to_ip[label]
            self.instructions[idx].arg = target

        return self.instructions

    def emit_expr(self, token: str):
        # IR expressions are already simple:
        # literal OR variable/temp.
        t = token.strip()

        if is_number(t):
            self.emit("PUSH", parse_number(t))
            return

        if is_bool(t):
            self.emit("PUSH", parse_bool(t))
            return

        if is_string(t):
            self.emit("PUSH", parse_string(t))
            return

        # otherwise it's a variable name (including temps)
        self.emit("LOAD", t)
