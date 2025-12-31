from dataclasses import dataclass
from typing import List, Dict, Optional

from parser import parse_file
from ast_nodes import (
    Program, Block, Decl, Assign, Print, If, While,
    Expr, Literal, Var, UnaryOp, BinaryOp
)

@dataclass
class IRProgram:
    lines: List[str]

    def __str__(self):
        return "\n".join(self.lines)


class IRGen:
    def __init__(self):
        self.lines: List[str] = []
        self.temp_count = 0
        self.label_count = 0

        # scope stack: each scope maps source name -> internal name
        self.scopes: List[Dict[str, str]] = [{}]
        self.var_id = 0

    # ---- basic helpers ----
    def new_temp(self) -> str:
        self.temp_count += 1
        return f"t{self.temp_count}"

    def new_label(self, prefix="L") -> str:
        self.label_count += 1
        return f"{prefix}{self.label_count}"

    def emit(self, s: str):
        self.lines.append(s)

    # ---- scope helpers ----
    def enter_scope(self):
        self.scopes.append({})

    def exit_scope(self):
        self.scopes.pop()

    def declare_var(self, name: str) -> str:
        # give every declaration a fresh internal name
        self.var_id += 1
        internal = f"{name}${self.var_id}"
        self.scopes[-1][name] = internal
        return internal

    def resolve_var(self, name: str) -> str:
        # nearest scope wins
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        # If this happens, semantic phase was skipped
        return name

    # ---- entry ----
    def generate(self, program: Program) -> IRProgram:
        for stmt in program.statements:
            self.gen_stmt(stmt)
        return IRProgram(self.lines)

    # ---- statements ----
    def gen_stmt(self, stmt):
        if isinstance(stmt, Block):
            self.enter_scope()
            for s in stmt.statements:
                self.gen_stmt(s)
            self.exit_scope()
            return

        if isinstance(stmt, Decl):
            internal = self.declare_var(stmt.name)
            rhs = self.gen_expr(stmt.expr)
            self.emit(f"{internal} = {rhs}")
            return

        if isinstance(stmt, Assign):
            internal = self.resolve_var(stmt.name)
            rhs = self.gen_expr(stmt.expr)
            self.emit(f"{internal} = {rhs}")
            return

        if isinstance(stmt, Print):
            val = self.gen_expr(stmt.expr)
            self.emit(f"print {val}")
            return

        if isinstance(stmt, If):
            self.gen_if(stmt)
            return

        if isinstance(stmt, While):
            self.gen_while(stmt)
            return

        raise RuntimeError(f"IRGen: unhandled stmt {type(stmt).__name__}")

    def gen_if(self, stmt: If):
        else_label = self.new_label("ELSE")
        end_label = self.new_label("ENDIF")

        cond = self.gen_expr(stmt.condition)
        self.emit(f"ifFalse {cond} goto {else_label}")

        self.gen_stmt(stmt.then_block)
        self.emit(f"goto {end_label}")

        self.emit(f"{else_label}:")
        if stmt.else_block:
            self.gen_stmt(stmt.else_block)

        self.emit(f"{end_label}:")

    def gen_while(self, stmt: While):
        start_label = self.new_label("WHILE")
        end_label = self.new_label("ENDWHILE")

        self.emit(f"{start_label}:")
        cond = self.gen_expr(stmt.condition)
        self.emit(f"ifFalse {cond} goto {end_label}")

        self.gen_stmt(stmt.body)
        self.emit(f"goto {start_label}")
        self.emit(f"{end_label}:")

    # ---- expressions ----
    def gen_expr(self, expr: Expr) -> str:
        if isinstance(expr, Literal):
            if expr.literal_type == "string":
                return f"\"{expr.value}\""
            if expr.literal_type == "bool":
                return "true" if expr.value else "false"
            return str(expr.value)

        if isinstance(expr, Var):
            return self.resolve_var(expr.name)

        if isinstance(expr, UnaryOp):
            right = self.gen_expr(expr.right)
            t = self.new_temp()
            self.emit(f"{t} = {expr.op} {right}")
            return t

        if isinstance(expr, BinaryOp):
            left = self.gen_expr(expr.left)
            right = self.gen_expr(expr.right)
            t = self.new_temp()
            self.emit(f"{t} = {left} {expr.op} {right}")
            return t

        raise RuntimeError(f"IRGen: unhandled expr {type(expr).__name__}")


# CLI remains same (you can keep the semantic check integration if you already added it)
if __name__ == "__main__":
    import sys
    from semantic import SemanticAnalyzer, SemanticError

    if len(sys.argv) != 2:
        print("Usage: python ir.py <file.mini>")
        sys.exit(1)

    try:
        program = parse_file(sys.argv[1])
        analyzer = SemanticAnalyzer()
        analyzer.analyze(program)

        gen = IRGen()
        ir = gen.generate(program)
        print(ir)

    except SemanticError as e:
        print("SEMANTIC ERROR:", e)
        sys.exit(1)
