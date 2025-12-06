import re

class Patterns:
    # Class Diagram Patterns
    CLASS_DEF = re.compile(r'^\s*(class|interface|abstract class|enum)\s+(?:"([^"]+)"|([\w<>]+))(?:\s+as\s+(\w+))?(?:\s*<<([^>]+)>>)?(?:\s*\{)?')
    PACKAGE = re.compile(r'^\s*(package|namespace)\s+(\w+)(?:\s*\{)?')
    RELATION = re.compile(r'^(?:"([^"]+)"|([\w<>]+))(?:\s+"([^"]+)")?\s+([-.<>|*o]+)\s+(?:"([^"]+)"\s+)?(?:"([^"]+)"|([\w<>]+))(?:\s*:\s*(.*))?$')
    NOTE_SINGLE = re.compile(r'note\s+(left|right|top|bottom)\s+of\s+(\w+)')
    
    # Activity Diagram Patterns
    PARTITION = re.compile(r'(?:partition|group)\s+"?([^"{]+)"?')
    IF = re.compile(r"if\s*\((.*?)\)")
    THEN = re.compile(r"then\s*\((.*?)\)")
    ELSEIF = re.compile(r"elseif\s*\((.*?)\)")
    ELSE = re.compile(r"else\s*\((.*?)\)")
    WHILE = re.compile(r"while\s*\((.*?)\)")
    WHILE_IS = re.compile(r"is\s*\((.*?)\)")
    ENDWHILE = re.compile(r"endwhile\s*\((.*?)\)")
    REPEAT_WHILE = re.compile(r"repeat while\s*\((.*?)\)")
    REPEAT_IS = re.compile(r"is\s*\((.*?)\)")
    SWITCH = re.compile(r"switch\s*\((.*?)\)")
    CASE = re.compile(r"case\s*\((.*?)\)")
    SWIMLANE = re.compile(r"<(.*?)>(.*)")
    STEREOTYPE = re.compile(r'<<([^>]+)>>')
