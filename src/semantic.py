from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from parser import parse_file
from ast_nodes import (
    Program, Block, Decl, Assign, Print, If, While,
    Expr, Literal, Var, UnaryOp, BinaryOp
)

# Errors
class SemanticError(Exception):
    pass

# Symbol Table with Scopes
@dataclass
class Symbol:
    name: str
    type_name: str  # "int", "float", "string", "bool"

class SymbolTable:
    def __init__(self):
        self.scopes: List[Dict[str, Symbol]] = [{}]

    def enter_scope(self):
        self.scopes.append({})

    def exit_scope(self):
        self.scopes.pop()

    def declare(self, name: str, type_name: str):
        current = self.scopes[-1]
        if name in current:
            raise SemanticError(f"Redeclaration of '{name}' in same scope.")
        current[name] = Symbol(name, type_name)

    def lookup(self, name: str) -> Symbol:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        raise SemanticError(f"Use of undeclared variable '{name}'.")

    def debug_dump(self):
        # Useful for later debugging
        out = []
        for i, scope in enumerate(self.scopes):
            out.append((i, list(scope.values())))
        return out

# Type system utilities
NUMERIC = {"int", "float"}
BOOL = {"bool"}
STRING = {"string"}

def promote_numeric(t1: str, t2: str) -> str:
    if t1 == "float" or t2 == "float":
        return "float"
    return "int"

# Semantic Analyzer
class SemanticAnalyzer:
    def __init__(self):
        self.symtab = SymbolTable()

    def analyze(self, program: Program):
        for stmt in program.statements:
            self.check_stmt(stmt)

    # ---- statements ----
    def check_stmt(self, stmt):
        from ast_nodes import Block, Decl, Assign, Print, If, While

        if isinstance(stmt, Block):
            self.symtab.enter_scope()
            for s in stmt.statements:
                self.check_stmt(s)
            self.symtab.exit_scope()
            return

        if isinstance(stmt, Decl):
            expr_type = self.check_expr(stmt.expr)
            # Declare first? In many languages, declaration happens before init check.
            # But for simplicity we already computed expr type; it's fine here.
            self.symtab.declare(stmt.name, stmt.type_name)

            if not self.can_assign(stmt.type_name, expr_type):
                raise SemanticError(
                    f"Type mismatch in declaration of '{stmt.name}': "
                    f"declared {stmt.type_name}, got {expr_type}."
                )
            return

        if isinstance(stmt, Assign):
            sym = self.symtab.lookup(stmt.name)
            expr_type = self.check_expr(stmt.expr)

            if not self.can_assign(sym.type_name, expr_type):
                raise SemanticError(
                    f"Type mismatch in assignment to '{stmt.name}': "
                    f"expected {sym.type_name}, got {expr_type}."
                )
            return

        if isinstance(stmt, Print):
            self.check_expr(stmt.expr)
            return

        if isinstance(stmt, If):
            cond_type = self.check_expr(stmt.condition)
            if cond_type != "bool":
                raise SemanticError(f"If condition must be bool, got {cond_type}.")
            # then / else blocks are Blocks in AST
            self.check_stmt(stmt.then_block)
            if stmt.else_block:
                self.check_stmt(stmt.else_block)
            return

        if isinstance(stmt, While):
            cond_type = self.check_expr(stmt.condition)
            if cond_type != "bool":
                raise SemanticError(f"While condition must be bool, got {cond_type}.")
            self.check_stmt(stmt.body)
            return

        raise SemanticError(f"Unknown statement type: {type(stmt).__name__}")

    # ---- expressions ----
    def check_expr(self, expr: Expr) -> str:
        if isinstance(expr, Literal):
            return expr.literal_type

        if isinstance(expr, Var):
            sym = self.symtab.lookup(expr.name)
            return sym.type_name

        if isinstance(expr, UnaryOp):
            right_t = self.check_expr(expr.right)
            op = expr.op

            if op == "!":
                if right_t != "bool":
                    raise SemanticError(f"Operator '!' requires bool, got {right_t}.")
                return "bool"

            if op == "-":
                if right_t not in NUMERIC:
                    raise SemanticError(f"Unary '-' requires numeric, got {right_t}.")
                return right_t

            raise SemanticError(f"Unknown unary operator '{op}'.")

        if isinstance(expr, BinaryOp):
            left_t = self.check_expr(expr.left)
            right_t = self.check_expr(expr.right)
            op = expr.op

            # Arithmetic
            if op in {"+", "-", "*", "/", "%"}:
                # allow string concatenation only for +
                if op == "+" and left_t == "string" and right_t == "string":
                    return "string"

                if left_t not in NUMERIC or right_t not in NUMERIC:
                    raise SemanticError(
                        f"Operator '{op}' requires numeric operands "
                        f"(or string+string for '+'), got {left_t} and {right_t}."
                    )
                # modulo: keep it int-only (simple rule)
                if op == "%" and (left_t != "int" or right_t != "int"):
                    raise SemanticError("Operator '%' requires int operands.")
                return promote_numeric(left_t, right_t)

            # Relational
            if op in {"<", ">", "<=", ">="}:
                if left_t not in NUMERIC or right_t not in NUMERIC:
                    raise SemanticError(
                        f"Operator '{op}' requires numeric operands, got {left_t} and {right_t}."
                    )
                return "bool"

            # Equality
            if op in {"==", "!="}:
                # simple rule: allow equality between same types
                if left_t != right_t:
                    # optional: allow int == float
                    if left_t in NUMERIC and right_t in NUMERIC:
                        return "bool"
                    raise SemanticError(
                        f"Operator '{op}' requires compatible operands, got {left_t} and {right_t}."
                    )
                return "bool"

            # Logical
            if op in {"&&", "||"}:
                if left_t != "bool" or right_t != "bool":
                    raise SemanticError(
                        f"Operator '{op}' requires bool operands, got {left_t} and {right_t}."
                    )
                return "bool"

            raise SemanticError(f"Unknown binary operator '{op}'.")

        raise SemanticError(f"Unknown expression type: {type(expr).__name__}")

    # ---- assignment compatibility ----
    def can_assign(self, target: str, source: str) -> bool:
        if target == source:
            return True
        # allow int -> float widening
        if target == "float" and source == "int":
            return True
        return False


# CLI
if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("Usage: python semantic.py <file.mini>")
        sys.exit(1)

    try:
        program = parse_file(sys.argv[1])
        analyzer = SemanticAnalyzer()
        analyzer.analyze(program)
        print("Semantic OK")
    except SemanticError as e:
        print("SEMANTIC ERROR:", e)
        sys.exit(1)
