from typing import List, Optional
from lexer import Token, lex_file
from ast_nodes import (
    Program, Block, Decl, Assign, Print, If, While,
    Expr, Literal, Var, UnaryOp, BinaryOp
)

# Parser error
class ParserError(Exception):
    pass

# Parser
class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.i = 0

    # ---- utilities ----
    def peek(self) -> Token:
        return self.tokens[self.i]

    def prev(self) -> Token:
        return self.tokens[self.i - 1]

    def at_end(self) -> bool:
        return self.peek().type == "EOF"

    def advance(self) -> Token:
        if not self.at_end():
            self.i += 1
        return self.prev()

    def check(self, *types) -> bool:
        if self.at_end():
            return False
        return self.peek().type in types

    def match(self, *types) -> bool:
        if self.check(*types):
            self.advance()
            return True
        return False

    def consume(self, ttype: str, msg: str) -> Token:
        if self.check(ttype):
            return self.advance()
        tok = self.peek()
        raise ParserError(f"{msg} at line {tok.line}, col {tok.col}. Found {tok.type}:{tok.value}")

    # ---- entry ----
    def parse(self) -> Program:
        stmts = self.parse_stmt_list(stop_types=("EOF",))
        return Program(stmts)

    # stmt_list -> stmt stmt_list | ε
    def parse_stmt_list(self, stop_types=("RBRACE", "EOF")):
        stmts = []
        while self.peek().type not in stop_types:
            stmts.append(self.parse_stmt())
        return stmts


    # stmt -> decl | assign | print_stmt | if_stmt | while_stmt | block
    def parse_stmt(self):
        if self.check("LET"):
            return self.parse_decl()
        if self.check("PRINT"):
            return self.parse_print()
        if self.check("IF"):
            return self.parse_if()
        if self.check("WHILE"):
            return self.parse_while()
        if self.check("LBRACE"):
            return self.parse_block()

        # assignment starts with ID
        if self.check("ID"):
            return self.parse_assign()

        tok = self.peek()
        raise ParserError(f"Unexpected token {tok.type}:{tok.value} at line {tok.line}, col {tok.col}")

    # decl -> LET ID COLON type ASSIGN expr SEMI
    def parse_decl(self):
        self.consume("LET", "Expected 'let'")
        name = self.consume("ID", "Expected identifier after 'let'").value
        self.consume("COLON", "Expected ':' after identifier")

        # type -> INT_T | FLOAT_T | STRING_T | BOOL_T
        if self.match("INT_T"):
            type_name = "int"
        elif self.match("FLOAT_T"):
            type_name = "float"
        elif self.match("STRING_T"):
            type_name = "string"
        elif self.match("BOOL_T"):
            type_name = "bool"
        else:
            tok = self.peek()
            raise ParserError(f"Expected type after ':' at line {tok.line}, col {tok.col}")

        self.consume("ASSIGN", "Expected '=' in declaration")
        expr = self.parse_expr()
        self.consume("SEMI", "Expected ';' after declaration")
        return Decl(name, type_name, expr)

    # assign -> ID ASSIGN expr SEMI
    def parse_assign(self):
        name = self.consume("ID", "Expected identifier").value
        self.consume("ASSIGN", "Expected '=' in assignment")
        expr = self.parse_expr()
        self.consume("SEMI", "Expected ';' after assignment")
        return Assign(name, expr)

    # print_stmt -> PRINT LPAREN expr RPAREN SEMI
    def parse_print(self):
        self.consume("PRINT", "Expected 'print'")
        self.consume("LPAREN", "Expected '(' after print")
        expr = self.parse_expr()
        self.consume("RPAREN", "Expected ')' after expression")
        self.consume("SEMI", "Expected ';' after print statement")
        return Print(expr)

    # if_stmt -> IF LPAREN expr RPAREN block else_part
    # else_part -> ELSE block | ε
    def parse_if(self):
        self.consume("IF", "Expected 'if'")
        self.consume("LPAREN", "Expected '(' after if")
        cond = self.parse_expr()
        self.consume("RPAREN", "Expected ')' after condition")
        then_block = self.parse_block()

        else_block = None
        if self.match("ELSE"):
            else_block = self.parse_block()

        return If(cond, then_block, else_block)

    # while_stmt -> WHILE LPAREN expr RPAREN block
    def parse_while(self):
        self.consume("WHILE", "Expected 'while'")
        self.consume("LPAREN", "Expected '(' after while")
        cond = self.parse_expr()
        self.consume("RPAREN", "Expected ')' after condition")
        body = self.parse_block()
        return While(cond, body)

    # block -> LBRACE stmt_list RBRACE
    def parse_block(self):
        self.consume("LBRACE", "Expected '{'")
        stmts = self.parse_stmt_list(stop_types=("RBRACE",))
        self.consume("RBRACE", "Expected '}' after block")
        return Block(stmts)

    # Expressions (precedence)
    def parse_expr(self) -> Expr:
        return self.parse_logic_or()

    def parse_logic_or(self):
        expr = self.parse_logic_and()
        while self.match("OR"):
            op = self.prev().value
            right = self.parse_logic_and()
            expr = BinaryOp(expr, op, right)
        return expr

    def parse_logic_and(self):
        expr = self.parse_equality()
        while self.match("AND"):
            op = self.prev().value
            right = self.parse_equality()
            expr = BinaryOp(expr, op, right)
        return expr

    def parse_equality(self):
        expr = self.parse_relational()
        while self.match("EQ", "NEQ"):
            op = self.prev().value
            right = self.parse_relational()
            expr = BinaryOp(expr, op, right)
        return expr

    def parse_relational(self):
        expr = self.parse_additive()
        while self.match("LT", "GT", "LE", "GE"):
            op = self.prev().value
            right = self.parse_additive()
            expr = BinaryOp(expr, op, right)
        return expr

    def parse_additive(self):
        expr = self.parse_multiplicative()
        while self.match("PLUS", "MINUS"):
            op = self.prev().value
            right = self.parse_multiplicative()
            expr = BinaryOp(expr, op, right)
        return expr

    def parse_multiplicative(self):
        expr = self.parse_unary()
        while self.match("MUL", "DIV", "MOD"):
            op = self.prev().value
            right = self.parse_unary()
            expr = BinaryOp(expr, op, right)
        return expr

    def parse_unary(self):
        if self.match("NOT", "MINUS"):
            op = self.prev().value
            right = self.parse_unary()
            return UnaryOp(op, right)
        return self.parse_primary()

    def parse_primary(self):
        if self.match("INT"):
            return Literal(int(self.prev().value), "int")
        if self.match("FLOAT"):
            return Literal(float(self.prev().value), "float")
        if self.match("STRING"):
            # strip quotes
            raw = self.prev().value
            return Literal(raw[1:-1], "string")
        if self.match("TRUE"):
            return Literal(True, "bool")
        if self.match("FALSE"):
            return Literal(False, "bool")
        if self.match("ID"):
            return Var(self.prev().value)
        if self.match("LPAREN"):
            expr = self.parse_expr()
            self.consume("RPAREN", "Expected ')' after expression")
            return expr

        tok = self.peek()
        raise ParserError(f"Expected expression at line {tok.line}, col {tok.col}. Found {tok.type}:{tok.value}")


# CLI test
def parse_file(path: str) -> Program:
    toks = lex_file(path)
    parser = Parser(toks)
    return parser.parse()

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("Usage: python parser.py <file.mini>")
        sys.exit(1)

    try:
        ast = parse_file(sys.argv[1])
        print(ast)
    except Exception as e:
        print("PARSER ERROR:", e)
        sys.exit(1)
