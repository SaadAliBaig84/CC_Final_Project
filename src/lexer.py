import re
from dataclasses import dataclass
from typing import List, Optional

# Token definition
@dataclass
class Token:
    type: str
    value: str
    line: int
    col: int

# Lexer
class LexerError(Exception):
    pass

class Lexer:
    KEYWORDS = {
        "let": "LET",
        "print": "PRINT",
        "if": "IF",
        "else": "ELSE",
        "while": "WHILE",
        "true": "TRUE",
        "false": "FALSE",
    }

    TYPES = {
        "int": "INT_T",
        "float": "FLOAT_T",
        "string": "STRING_T",
        "bool": "BOOL_T",
    }

    # Order matters: longer operators first
    TOKEN_SPECS = [
        ("COMMENT",   r"//[^\n]*"),
        ("WHITESPACE",r"[ \t\r]+"),
        ("NEWLINE",   r"\n"),

        # Multi-char operators
        ("LE",        r"<="),
        ("GE",        r">="),
        ("EQ",        r"=="),
        ("NEQ",       r"!="),
        ("AND",       r"&&"),
        ("OR",        r"\|\|"),

        # Single-char operators
        ("LT",        r"<"),
        ("GT",        r">"),
        ("PLUS",      r"\+"),
        ("MINUS",     r"-"),
        ("MUL",       r"\*"),
        ("DIV",       r"/"),
        ("MOD",       r"%"),
        ("NOT",       r"!"),
        ("ASSIGN",    r"="),

        # Separators
        ("LPAREN",    r"\("),
        ("RPAREN",    r"\)"),
        ("LBRACE",    r"\{"),
        ("RBRACE",    r"\}"),
        ("SEMI",      r";"),
        ("COLON",     r":"),

        # Literals
        ("FLOAT",     r"\d+\.\d+"),
        ("INT",       r"\d+"),
        ("STRING",    r"\"([^\"\\]|\\.)*\""),

        # Identifiers (keywords resolved later)
        ("ID",        r"[A-Za-z_][A-Za-z0-9_]*"),
    ]

    MASTER_RE = re.compile("|".join(
        f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPECS
    ))

    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.line = 1
        self.col = 1

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []
        i = 0
        text = self.text

        while i < len(text):
            m = self.MASTER_RE.match(text, i)
            if not m:
                ch = text[i]
                raise LexerError(f"Unexpected character '{ch}' at line {self.line}, col {self.col}")

            kind = m.lastgroup
            value = m.group(kind)

            if kind == "WHITESPACE" or kind == "COMMENT":
                # just advance columns
                self._advance(value)
            elif kind == "NEWLINE":
                self._newline()
            elif kind == "ID":
                # resolve keywords and types
                if value in self.KEYWORDS:
                    tok_type = self.KEYWORDS[value]
                elif value in self.TYPES:
                    tok_type = self.TYPES[value]
                else:
                    tok_type = "ID"
                tokens.append(Token(tok_type, value, self.line, self.col))
                self._advance(value)
            else:
                tokens.append(Token(kind, value, self.line, self.col))
                self._advance(value)

            i = m.end()

        tokens.append(Token("EOF", "", self.line, self.col))
        return tokens

    def _advance(self, s: str):
        # update column based on consumed length
        self.col += len(s)

    def _newline(self):
        self.line += 1
        self.col = 1


# Small helper for file usage
def lex_file(path: str) -> List[Token]:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    lexer = Lexer(text)
    return lexer.tokenize()


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("Usage: python lexer.py <file.mini>")
        sys.exit(1)

    try:
        toks = lex_file(sys.argv[1])
        for t in toks:
            print(f"{t.line}:{t.col}  {t.type:<8}  {t.value}")
    except LexerError as e:
        print("LEXER ERROR:", e)
        sys.exit(1)
