from dataclasses import dataclass
from typing import List, Dict, Any, Tuple


@dataclass
class Instruction:
    op: str
    arg: Any = None


class VMError(Exception):
    pass


class VM:
    def __init__(self, instructions: List[Instruction]):
        self.instructions = instructions
        self.ip = 0
        self.stack: List[Any] = []
        self.vars: Dict[str, Any] = {}

    def run(self):
        while self.ip < len(self.instructions):
            ins = self.instructions[self.ip]
            op = ins.op
            arg = ins.arg

            if op == "PUSH":
                self.stack.append(arg)

            elif op == "LOAD":
                if arg not in self.vars:
                    raise VMError(f"VM: variable '{arg}' not initialized")
                self.stack.append(self.vars[arg])

            elif op == "STORE":
                if not self.stack:
                    raise VMError("VM: stack underflow on STORE")
                self.vars[arg] = self.stack.pop()

            elif op == "UNARY":
                self._unary(arg)

            elif op == "BIN":
                self._binary(arg)

            elif op == "JMP":
                self.ip = arg
                continue

            elif op == "JMP_FALSE":
                if not self.stack:
                    raise VMError("VM: stack underflow on JMP_FALSE")
                cond = self.stack.pop()
                if not bool(cond):
                    self.ip = arg
                    continue

            elif op == "PRINT":
                if not self.stack:
                    raise VMError("VM: stack underflow on PRINT")
                val = self.stack.pop()
                print(val)

            else:
                raise VMError(f"VM: unknown instruction {op}")

            self.ip += 1

    def _unary(self, op: str):
        if not self.stack:
            raise VMError("VM: stack underflow on UNARY")
        x = self.stack.pop()

        if op == "!":
            self.stack.append(not bool(x))
        elif op == "-":
            self.stack.append(-x)
        else:
            raise VMError(f"VM: unknown unary op '{op}'")

    def _binary(self, op: str):
        if len(self.stack) < 2:
            raise VMError("VM: stack underflow on BIN")
        b = self.stack.pop()
        a = self.stack.pop()

        if op == "+": self.stack.append(a + b)
        elif op == "-": self.stack.append(a - b)
        elif op == "*": self.stack.append(a * b)
        elif op == "/": self.stack.append(a / b)
        elif op == "%": self.stack.append(a % b)

        elif op == "<": self.stack.append(a < b)
        elif op == ">": self.stack.append(a > b)
        elif op == "<=": self.stack.append(a <= b)
        elif op == ">=": self.stack.append(a >= b)
        elif op == "==": self.stack.append(a == b)
        elif op == "!=": self.stack.append(a != b)

        elif op == "&&": self.stack.append(bool(a) and bool(b))
        elif op == "||": self.stack.append(bool(a) or bool(b))

        else:
            raise VMError(f"VM: unknown binary op '{op}'")
