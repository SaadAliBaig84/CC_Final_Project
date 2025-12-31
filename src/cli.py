# src/cli.py
import sys

from lexer import lex_file
from parser import parse_file
from semantic import SemanticAnalyzer, SemanticError
from ir import IRGen
from optimizer import Optimizer
from codegen import CodeGen
from vm import VM


def banner(title: str):
    print("\n" + "=" * 10 + f" {title} " + "=" * 10)


def cmd_tokens(path: str):
    banner("TOKENS")
    toks = lex_file(path)
    for t in toks:
        print(f"{t.line}:{t.col}  {t.type:<8}  {t.value}")


def cmd_ast(path: str):
    banner("AST")
    program = parse_file(path)
    print(program)


def cmd_sem(path: str):
    banner("SEMANTIC CHECK")
    program = parse_file(path)
    analyzer = SemanticAnalyzer()
    analyzer.analyze(program)
    print("Semantic OK ✅")


def cmd_ir(path: str):
    banner("RAW IR (TAC)")
    program = parse_file(path)
    analyzer = SemanticAnalyzer()
    analyzer.analyze(program)

    gen = IRGen()
    ir = gen.generate(program)
    print(ir)


def cmd_opt(path: str):
    banner("OPTIMIZATION")
    program = parse_file(path)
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


def cmd_bc(path: str):
    banner("BYTECODE")
    program = parse_file(path)
    analyzer = SemanticAnalyzer()
    analyzer.analyze(program)

    gen = IRGen()
    ir = gen.generate(program)

    opt = Optimizer()
    opt_ir = opt.optimize(ir)

    cg = CodeGen()
    bytecode = cg.compile(opt_ir)

    # Only show bytecode here to avoid repetition with `opt`
    for idx, ins in enumerate(bytecode):
        if ins.arg is None:
            print(f"{idx:03}: {ins.op}")
        else:
            print(f"{idx:03}: {ins.op} {ins.arg}")


def cmd_run(path: str):
    banner("RUN")
    program = parse_file(path)
    analyzer = SemanticAnalyzer()
    analyzer.analyze(program)

    gen = IRGen()
    ir = gen.generate(program)

    opt = Optimizer()
    opt_ir = opt.optimize(ir)

    cg = CodeGen()
    bytecode = cg.compile(opt_ir)

    vm = VM(bytecode)
    vm.run()


def usage():
    print("Usage:")
    print("  python cli.py tokens <file.mini>")
    print("  python cli.py ast    <file.mini>")
    print("  python cli.py sem    <file.mini>")
    print("  python cli.py ir     <file.mini>")
    print("  python cli.py opt    <file.mini>")
    print("  python cli.py bc     <file.mini>")
    print("  python cli.py run    <file.mini>")


def main():
    if len(sys.argv) != 3:
        usage()
        sys.exit(1)

    cmd = sys.argv[1]
    path = sys.argv[2]

    try:
        if cmd == "tokens":
            cmd_tokens(path)
        elif cmd == "ast":
            cmd_ast(path)
        elif cmd == "sem":
            cmd_sem(path)
        elif cmd == "ir":
            cmd_ir(path)
        elif cmd == "opt":
            cmd_opt(path)
        elif cmd == "bc":
            cmd_bc(path)
        elif cmd == "run":
            cmd_run(path)
        else:
            print(f"Unknown command '{cmd}'\n")
            usage()
            sys.exit(1)

    except SemanticError as e:
        banner("SEMANTIC ERROR")
        print(e)
        sys.exit(1)


if __name__ == "__main__":
    main()
