from dataclasses import dataclass
from typing import List, Optional, Union

# Program / Statements

@dataclass
class Program:
    statements: List["Stmt"]

class Stmt:
    pass

@dataclass
class Block(Stmt):
    statements: List[Stmt]

@dataclass
class Decl(Stmt):
    name: str
    type_name: str
    expr: "Expr"

@dataclass
class Assign(Stmt):
    name: str
    expr: "Expr"

@dataclass
class Print(Stmt):
    expr: "Expr"

@dataclass
class If(Stmt):
    condition: "Expr"
    then_block: Block
    else_block: Optional[Block]

@dataclass
class While(Stmt):
    condition: "Expr"
    body: Block

# Expressions
class Expr:
    pass

@dataclass
class Literal(Expr):
    value: Union[int, float, str, bool]
    literal_type: str  # "int", "float", "string", "bool"

@dataclass
class Var(Expr):
    name: str

@dataclass
class UnaryOp(Expr):
    op: str
    right: Expr

@dataclass
class BinaryOp(Expr):
    left: Expr
    op: str
    right: Expr
