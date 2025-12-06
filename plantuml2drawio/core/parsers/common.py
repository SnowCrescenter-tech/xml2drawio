class LineReader:
    def __init__(self, lines):
        self.lines = lines
        self.pos = 0
    
    def has_next(self):
        return self.pos < len(self.lines)
    
    def peek(self):
        if self.has_next():
            return self.lines[self.pos]
        return None
    
    def next(self):
        if self.has_next():
            line = self.lines[self.pos]
            self.pos += 1
            return line
        return None
