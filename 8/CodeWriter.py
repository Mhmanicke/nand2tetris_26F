from pathlib import Path

class CodeWriter:
    def __init__(self, output, bootstrap=False):
        self.file = open(output, 'w')
        self.filename = 'Bootstrap'
        self.function = ''
        self.counter = 0
        if bootstrap:
            self.writeInit()

    def emit(self, *lines):
        self.file.write('\n'.join(lines) + '\n')

    def writeComment(self, comment):
        self.emit('// ' + comment)

    def setFileName(self, filename):
        self.filename = Path(filename).stem
        self.function = ''

    def unique(self, prefix):
        self.counter += 1
        return f'__VM${prefix}.{self.counter}'

    def pushD(self):
        # Store D at the next free stack position, then increment SP.
        self.emit('@SP', 'A=M', 'M=D', '@SP', 'M=M+1')

    def popD(self):
        # Decrement SP and load the top value into D.
        self.emit('@SP', 'AM=M-1', 'D=M')

    def writeArithmetic(self, command):
        binary = {'add':'D+M', 'sub':'M-D', 'and':'D&M', 'or':'D|M'}
        if command in binary:
            self.popD()
            self.emit('@SP', 'A=M-1', 'M='+binary[command])
        elif command in ('neg', 'not'):
            self.emit('@SP', 'A=M-1', 'M=-M' if command == 'neg' else 'M=!M')
        elif command in ('eq', 'gt', 'lt'):
            self.writeComparison(command)
        else:
            raise ValueError(command)

    def writeComparison(self, command):
        # Compare x (second from top) and y (top), avoiding signed overflow.
        true = self.unique('TRUE')
        false = self.unique('FALSE')
        end = self.unique('END')
        self.popD()
        self.emit('@R13', 'M=D')
        if command != 'eq':
            negative = self.unique('XNEG')
            same = self.unique('SAME')
            self.emit('@SP', 'A=M-1', 'D=M', '@'+negative, 'D;JLT',
                      '@R13', 'D=M', '@'+(true if command == 'gt' else false), 'D;JLT',
                      '@'+same, '0;JMP', '('+negative+')', '@R13', 'D=M',
                      '@'+(true if command == 'lt' else false), 'D;JGE', '('+same+')')
        jump = {'eq':'JEQ', 'gt':'JGT', 'lt':'JLT'}[command]
        self.emit('@R13', 'D=M', '@SP', 'A=M-1', 'D=M-D', '@'+true, 'D;'+jump,
                  '('+false+')', '@SP', 'A=M-1', 'M=0', '@'+end, '0;JMP',
                  '('+true+')', '@SP', 'A=M-1', 'M=-1', '('+end+')')

    def writePushPop(self, command, segment, index):
        bases = {'local':'LCL', 'argument':'ARG', 'this':'THIS', 'that':'THAT'}
        if segment == 'constant':
            self.emit('@'+str(index), 'D=A')
            self.pushD()
            return
        if segment in bases:
            self.emit('@'+str(index), 'D=A', '@'+bases[segment], 'D=D+M')
        else:
            if segment == 'static':
                address = f'{self.filename}.{index}'
            elif segment == 'temp':
                address = str(5+index)
            elif segment == 'pointer':
                address = ['THIS', 'THAT'][index]
            else:
                raise ValueError(segment)
            self.emit('@'+address, 'D=A')
        if command == 'C_PUSH':
            self.emit('A=D', 'D=M')
            self.pushD()
        else:
            self.emit('@R13', 'M=D')
            self.popD()
            self.emit('@R13', 'A=M', 'M=D')

    def scopedLabel(self, label):
        return f'{self.function or self.filename}${label}'

    def writeLabel(self, label):
        self.emit('('+self.scopedLabel(label)+')')

    def writeGoto(self, label):
        self.emit('@'+self.scopedLabel(label), '0;JMP')

    def writeIf(self, label):
        self.popD()
        self.emit('@'+self.scopedLabel(label), 'D;JNE')

    def writeFunction(self, functionName, nVars):
        self.function = functionName
        self.emit('('+functionName+')')
        # Every local variable begins at zero.
        for _ in range(nVars):
            self.emit('@0', 'D=A')
            self.pushD()

    def writeCall(self, functionName, nArgs):
        # Save the return address and the caller's segment pointers.
        ret = self.unique((self.function or self.filename)+'$ret')
        self.emit('@'+ret, 'D=A')
        self.pushD()
        for segment in ('LCL', 'ARG', 'THIS', 'THAT'):
            self.emit('@'+segment, 'D=M')
            self.pushD()
        # ARG = SP - 5 - nArgs; LCL = SP.
        self.emit('@SP', 'D=M', '@5', 'D=D-A', '@'+str(nArgs), 'D=D-A', '@ARG', 'M=D',
                  '@SP', 'D=M', '@LCL', 'M=D', '@'+functionName, '0;JMP', '('+ret+')')

    def writeReturn(self):
        # R13 = FRAME; R14 = saved return address.
        self.emit('@LCL', 'D=M', '@R13', 'M=D', '@5', 'A=D-A', 'D=M', '@R14', 'M=D')
        # Put the return value in argument[0], then reposition SP.
        self.popD()
        self.emit('@ARG', 'A=M', 'M=D', '@ARG', 'D=M+1', '@SP', 'M=D')
        # Restore the caller's segment pointers in reverse order.
        for segment in ('THAT', 'THIS', 'ARG', 'LCL'):
            self.emit('@R13', 'AM=M-1', 'D=M', '@'+segment, 'M=D')
        self.emit('@R14', 'A=M', '0;JMP')

    def writeInit(self):
        self.writeComment('Bootstrap: SP = 256; call Sys.init 0')
        self.emit('@256', 'D=A', '@SP', 'M=D')
        self.writeCall('Sys.init', 0)
        halt = self.unique('BOOT_HALT')
        self.emit('('+halt+')', '@'+halt, '0;JMP')

    def close(self):
        self.file.close()
