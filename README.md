# CC_Final_Project — A Compiler for a Subset of C

A compiler pipeline written in Python for a subset of the C language, built as a final project for a Compiler Construction course. The pipeline takes source code through every classical stage of compilation: lexical analysis, parsing, semantic checking, intermediate representation, optimization, code generation, and execution on a custom stack-based virtual machine.

## Pipeline Overview

```
source (.mini)
     │
     ▼
  Lexer            → tokenizes the source into a stream of tokens
     │
     ▼
  Parser           → recursive-descent parsing into an Abstract Syntax Tree (AST)
     │
     ▼
  Semantic Analyzer → type checking and scope resolution
     │
     ▼
  IR Generator      → lowers the AST into three-address code (TAC)
     │
     ▼
  Optimizer         → constant folding and simplification on the IR
     │
     ▼
  Code Generator    → compiles optimized IR into stack-based bytecode
     │
     ▼
  Virtual Machine   → executes the bytecode
```

Each stage is independently runnable through the CLI, which makes it easy to inspect the output of the pipeline at any point, from raw tokens to final execution.

## Project Structure

```
CC_Final_Project/
├── src/
│   ├── lexer.py       # Tokenizer
│   ├── parser.py      # Recursive-descent parser → AST
│   ├── ast_nodes.py   # AST node definitions
│   ├── semantic.py    # Type checking & scope resolution
│   ├── ir.py           # IR generation (three-address code)
│   ├── optimizer.py   # Constant folding & IR simplification
│   ├── codegen.py     # Bytecode code generation
│   ├── vm.py          # Stack-based virtual machine
│   └── cli.py         # Command-line entry point
└── tests/             # Sample/test programs used to validate the pipeline
```

## Requirements

- Python 3.8+
- No external dependencies — the entire pipeline is implemented using the Python standard library.

## Usage

Run any stage of the pipeline against a source file (`.mini` extension) using the CLI:

```bash
python src/cli.py tokens <file.mini>   # Print the token stream
python src/cli.py ast    <file.mini>   # Print the parsed AST
python src/cli.py sem    <file.mini>   # Run semantic analysis (type checking, scoping)
python src/cli.py ir     <file.mini>   # Print the generated IR (three-address code)
python src/cli.py opt    <file.mini>   # Print IR before and after optimization
python src/cli.py bc     <file.mini>   # Print the compiled bytecode
python src/cli.py run    <file.mini>   # Compile and execute the program on the VM
```

### Example

```bash
python src/cli.py run examples/factorial.mini
```

This parses the source, checks it semantically, lowers it to IR, optimizes the IR, compiles it to bytecode, and finally executes it on the virtual machine, printing any output produced by the program's `print` statements.

## Language Features

The compiler supports a subset of C, including:
- Variable declarations and assignment
- Arithmetic and comparison operators (`+ - * / % < > <= >= == !=`)
- Logical operators (`&& ||`) and unary operators (`! -`)
- Conditional branching and loops (compiled to labeled jumps in the IR)
- `print` statements for output

## Optimization

The optimizer performs **constant folding**: expressions involving known constant values are evaluated at compile time and simplified directly in the IR, reducing redundant computation before code generation.

## Virtual Machine

The bytecode is executed on a custom stack-based VM supporting instructions such as `PUSH`, `LOAD`, `STORE`, `BIN`, `UNARY`, `JMP`, `JMP_FALSE`, and `PRINT`, operating over an evaluation stack and a variable table.

## Author

Saad Ali Baig — Compiler Construction course project
