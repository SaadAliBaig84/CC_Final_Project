import re
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple

from parser import parse_file
from semantic import SemanticAnalyzer, SemanticError
from ir import IRGen, IRProgram


# Small, practical optimizer for our TAC.
# Nothing fancy. Just enough to show the idea clearly.

BINOP_RE = re.compile(r"^(t\d+)\s*=\s*(.+)\s*([+\-*/%]|==|!=|<=|>=|<|>|\&\&|\|\|)\s*(.+)$")
UNARY_RE = re.compile(r"^(t\d+)\s*=\s*([!\-])\s*(.+)$")
IDENT = r"[A-Za-z_][A-Za-z0-9_\$]*"
ASSIGN_RE = re.compile(rf"^({IDENT}|t\d+)\s*=\s*(.+)$")


LABEL_RE = re.compile(rf"^{IDENT}:\s*$")
IFFALSE_RE = re.compile(r"^ifFalse\s+(.+)\s+goto\s+([A-Za-z_]\w*)$")
GOTO_RE = re.compile(r"^goto\s+([A-Za-z_]\w*)$")
PRINT_RE = re.compile(r"^print\s+(.+)$")


def is_number(s: str) -> bool:
    return re.fullmatch(r"\d+(\.\d+)?", s.strip()) is not None

def to_number(s: str):
    s = s.strip()
    if "." in s:
        return float(s)
    return int(s)

def is_bool_lit(s: str) -> bool:
    s = s.strip()
    return s in ("true", "false")

def to_bool(s: str) -> bool:
    return s.strip() == "true"

def render_value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        # keep it readable; don't go full scientific
        # also avoid trailing .0 noise if it's clean
        if v.is_integer():
            return str(int(v))
        return str(v)
    return str(v)


class Optimizer:
    def __init__(self):
        # mapping temp -> constant literal string
        # e.g., t1 -> "7"
        self.consts: Dict[str, str] = {}

    def optimize(self, ir: IRProgram) -> IRProgram:
        lines = ir.lines[:]

        # pass 1: fold constants and track simple temp constants
        folded = self.constant_folding(lines)

        # pass 2: tiny dead-temp cleanup
        cleaned = self.dead_temp_cleanup(folded)

        return IRProgram(cleaned)

    def constant_folding(self, lines: List[str]) -> List[str]:
        out: List[str] = []
        self.consts.clear()

        for line in lines:
            raw = line.strip()
            if not raw:
                continue

            # Don't mess with labels/jumps/prints beyond substitution
            if LABEL_RE.match(raw) or GOTO_RE.match(raw):
                out.append(line)
                continue

            m_if = IFFALSE_RE.match(raw)
            if m_if:
                cond = self.substitute(m_if.group(1))
                label = m_if.group(2)
                out.append(f"ifFalse {cond} goto {label}")
                continue

            m_pr = PRINT_RE.match(raw)
            if m_pr:
                val = self.substitute(m_pr.group(1))
                out.append(f"print {val}")
                continue

            # unary temp
            m_un = UNARY_RE.match(raw)
            if m_un:
                t, op, rhs = m_un.group(1), m_un.group(2), m_un.group(3)
                rhs2 = self.substitute(rhs)

                folded_val = self.try_fold_unary(op, rhs2)
                if folded_val is not None:
                    lit = render_value(folded_val)
                    self.consts[t] = lit
                    out.append(f"{t} = {lit}")
                else:
                    # we can't fold, but we can still replace known temps
                    out.append(f"{t} = {op} {rhs2}")
                    # no longer safe to treat t as const unless rhs is literal
                    self.consts.pop(t, None)
                continue

            # binary temp
            m_bin = BINOP_RE.match(raw)
            if m_bin:
                t, left, op, right = m_bin.group(1), m_bin.group(2), m_bin.group(3), m_bin.group(4)
                left2 = self.substitute(left)
                right2 = self.substitute(right)

                folded_val = self.try_fold_binary(left2, op, right2)
                if folded_val is not None:
                    lit = render_value(folded_val)
                    self.consts[t] = lit
                    out.append(f"{t} = {lit}")
                else:
                    out.append(f"{t} = {left2} {op} {right2}")
                    self.consts.pop(t, None)
                continue

            # general assignment (var = something)
            m_as = ASSIGN_RE.match(raw)
            if m_as:
                lhs, rhs = m_as.group(1), m_as.group(2)
                rhs2 = self.substitute(rhs)

                # If assigning a literal to a temp, track it.
                if re.fullmatch(r"t\d+", lhs) and (is_number(rhs2) or is_bool_lit(rhs2) or rhs2.startswith("\"")):
                    self.consts[lhs] = rhs2.strip()
                else:
                    # If we overwrite a temp with non-literal, drop const marking
                    if re.fullmatch(r"t\d+", lhs):
                        self.consts.pop(lhs, None)

                out.append(f"{lhs} = {rhs2}")
                continue

            # fallback: keep line
            out.append(line)

        return out

    def substitute(self, expr: str) -> str:
        # Very light substitution. We're not parsing full expressions here.
        # Just replace exact temp tokens if we know they're constants.
        s = expr.strip()
        # split for safe replacement by tokens
        parts = re.split(r"(\W)", s)
        for i, p in enumerate(parts):
            if p in self.consts:
                parts[i] = self.consts[p]
        return "".join(parts).strip()

    def try_fold_unary(self, op: str, rhs: str):
        rhs = rhs.strip()

        if op == "!":
            if is_bool_lit(rhs):
                return not to_bool(rhs)
            return None

        if op == "-":
            if is_number(rhs):
                return -to_number(rhs)
            return None

        return None

    def try_fold_binary(self, left: str, op: str, right: str):
        left = left.strip()
        right = right.strip()

        # logical
        if op in ("&&", "||"):
            if is_bool_lit(left) and is_bool_lit(right):
                l = to_bool(left)
                r = to_bool(right)
                return (l and r) if op == "&&" else (l or r)
            return None

        # comparisons
        if op in ("<", ">", "<=", ">=", "==", "!="):
            # bool comparisons for == !=
            if is_bool_lit(left) and is_bool_lit(right) and op in ("==", "!="):
                l = to_bool(left)
                r = to_bool(right)
                return (l == r) if op == "==" else (l != r)

            if is_number(left) and is_number(right):
                l = to_number(left)
                r = to_number(right)
                if op == "<": return l < r
                if op == ">": return l > r
                if op == "<=": return l <= r
                if op == ">=": return l >= r
                if op == "==": return l == r
                if op == "!=": return l != r
            return None

        # arithmetic
        if op in ("+", "-", "*", "/", "%"):
            if is_number(left) and is_number(right):
                l = to_number(left)
                r = to_number(right)

                if op == "+": return l + r
                if op == "-": return l - r
                if op == "*": return l * r
                if op == "/":
                    # avoid division by zero folding
                    if r == 0:
                        return None
                    return l / r
                if op == "%":
                    # keep % simple: only fold if both are ints
                    if isinstance(l, int) and isinstance(r, int) and r != 0:
                        return l % r
                    return None
            return None

        return None

    def dead_temp_cleanup(self, lines: List[str]) -> List[str]:
        # We only remove lines like: tX = ...
        # if tX is never used later.
        # This is safe and easy to explain in viva.

        # collect usage counts
        uses: Dict[str, int] = {}

        def add_use(tok: str):
            if re.fullmatch(r"t\d+", tok):
                uses[tok] = uses.get(tok, 0) + 1

        # first pass: count uses from RHS of assignments, conditions, prints
        for line in lines:
            raw = line.strip()
            if not raw:
                continue

            if LABEL_RE.match(raw) or GOTO_RE.match(raw):
                continue

            m_if = IFFALSE_RE.match(raw)
            if m_if:
                for tok in re.findall(r"t\d+", m_if.group(1)):
                    add_use(tok)
                continue

            m_pr = PRINT_RE.match(raw)
            if m_pr:
                for tok in re.findall(r"t\d+", m_pr.group(1)):
                    add_use(tok)
                continue

            m_as = ASSIGN_RE.match(raw)
            if m_as:
                rhs = m_as.group(2)
                for tok in re.findall(r"t\d+", rhs):
                    add_use(tok)

        # second pass: drop unused temp assignments
        out: List[str] = []
        for line in lines:
            raw = line.strip()
            m_as = ASSIGN_RE.match(raw)
            if m_as:
                lhs = m_as.group(1)
                if re.fullmatch(r"t\d+", lhs):
                    if uses.get(lhs, 0) == 0:
                        # unused temp, toss it
                        continue
            out.append(line)

        return out


# CLI
if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("Usage: python optimizer.py <file.mini>")
        sys.exit(1)

    try:
        program = parse_file(sys.argv[1])

        # keep the pipeline honest
        analyzer = SemanticAnalyzer()
        analyzer.analyze(program)

        gen = IRGen()
        ir = gen.generate(program)

        opt = Optimizer()
        opt_ir = opt.optimize(ir)

        print("---- IR ----")
        print(ir)
        print("\n---- Optimized IR ----")
        print(opt_ir)

    except SemanticError as e:
        print("SEMANTIC ERROR:", e)
        sys.exit(1)
