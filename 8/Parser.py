class Parser:
    """Read VM commands, ignoring comments and blank lines."""
    def __init__(self, filename):
        with open(filename) as file:
            self.commands = [line.split('//', 1)[0].strip() for line in file]
        self.commands = [line for line in self.commands if line]
        self.index = 0
        self.current = []

    def hasMoreCommands(self):
        return self.index < len(self.commands)

    def advance(self):
        self.current = self.commands[self.index].split()
        self.index += 1

    def commandType(self):
        types = {'push':'C_PUSH', 'pop':'C_POP', 'label':'C_LABEL',
                 'goto':'C_GOTO', 'if-goto':'C_IF', 'function':'C_FUNCTION',
                 'call':'C_CALL', 'return':'C_RETURN'}
        return types.get(self.current[0], 'C_ARITHMETIC')

    def arg1(self):
        return self.current[0] if self.commandType() == 'C_ARITHMETIC' else self.current[1]

    def arg2(self):
        return int(self.current[2])

    def curLine(self):
        return ' '.join(self.current)

