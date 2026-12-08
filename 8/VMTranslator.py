import sys
from pathlib import Path
from Parser import Parser
from CodeWriter import CodeWriter


def translate(source):
    source = Path(source).resolve()
    if source.is_dir():
        files = sorted(source.glob('*.vm'))
        output = source / (source.name + '.asm')
    elif source.is_file() and source.suffix == '.vm':
        files = [source]
        output = source.with_suffix('.asm')
    else:
        raise ValueError('Provide a .vm file or a directory of .vm files.')
    if not files:
        raise ValueError('No VM files found.')

    # Project 8 requires bootstrap only when translating multiple files.
    writer = CodeWriter(output, bootstrap=len(files) > 1)
    try:
        for filename in files:
            writer.setFileName(filename)
            parser = Parser(filename)
            while parser.hasMoreCommands():
                parser.advance()
                command = parser.commandType()
                writer.writeComment(parser.curLine())
                if command == 'C_ARITHMETIC':
                    writer.writeArithmetic(parser.arg1())
                elif command in ('C_PUSH', 'C_POP'):
                    writer.writePushPop(command, parser.arg1(), parser.arg2())
                elif command == 'C_LABEL':
                    writer.writeLabel(parser.arg1())
                elif command == 'C_GOTO':
                    writer.writeGoto(parser.arg1())
                elif command == 'C_IF':
                    writer.writeIf(parser.arg1())
                elif command == 'C_FUNCTION':
                    writer.writeFunction(parser.arg1(), parser.arg2())
                elif command == 'C_CALL':
                    writer.writeCall(parser.arg1(), parser.arg2())
                elif command == 'C_RETURN':
                    writer.writeReturn()
    finally:
        writer.close()
    print(f'Created {output}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print('Usage: python VMTranslator.py <file.vm or folder>')
        sys.exit(1)
    translate(sys.argv[1])

