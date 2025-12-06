import re
import html
import unicodedata
import os
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

class TextUtils:
    # PlantUML 颜色名称到十六进制的映射
    COLOR_MAP = {
        # 基础颜色
        "black": "#000000", "white": "#FFFFFF", "red": "#FF0000",
        "green": "#008000", "blue": "#0000FF", "yellow": "#FFFF00",
        "orange": "#FFA500", "purple": "#800080", "pink": "#FFC0CB",
        "gray": "#808080", "grey": "#808080", "brown": "#A52A2A",
        "cyan": "#00FFFF", "magenta": "#FF00FF",
        # 扩展颜色 (常用)
        "aliceblue": "#F0F8FF", "antiquewhite": "#FAEBD7", "aqua": "#00FFFF",
        "aquamarine": "#7FFFD4", "azure": "#F0FFFF", "beige": "#F5F5DC",
        "bisque": "#FFE4C4", "blanchedalmond": "#FFEBCD", "blueviolet": "#8A2BE2",
        "burlywood": "#DEB887", "cadetblue": "#5F9EA0", "chartreuse": "#7FFF00",
        "chocolate": "#D2691E", "coral": "#FF7F50", "cornflowerblue": "#6495ED",
        "cornsilk": "#FFF8DC", "crimson": "#DC143C", "darkblue": "#00008B",
        "darkcyan": "#008B8B", "darkgoldenrod": "#B8860B", "darkgray": "#A9A9A9",
        "darkgreen": "#006400", "darkkhaki": "#BDB76B", "darkmagenta": "#8B008B",
        "darkolivegreen": "#556B2F", "darkorange": "#FF8C00", "darkorchid": "#9932CC",
        "darkred": "#8B0000", "darksalmon": "#E9967A", "darkseagreen": "#8FBC8F",
        "darkslateblue": "#483D8B", "darkslategray": "#2F4F4F", "darkturquoise": "#00CED1",
        "darkviolet": "#9400D3", "deeppink": "#FF1493", "deepskyblue": "#00BFFF",
        "dimgray": "#696969", "dodgerblue": "#1E90FF", "firebrick": "#B22222",
        "floralwhite": "#FFFAF0", "forestgreen": "#228B22", "fuchsia": "#FF00FF",
        "gainsboro": "#DCDCDC", "ghostwhite": "#F8F8FF", "gold": "#FFD700",
        "goldenrod": "#DAA520", "greenyellow": "#ADFF2F", "honeydew": "#F0FFF0",
        "hotpink": "#FF69B4", "indianred": "#CD5C5C", "indigo": "#4B0082",
        "ivory": "#FFFFF0", "khaki": "#F0E68C", "lavender": "#E6E6FA",
        "lavenderblush": "#FFF0F5", "lawngreen": "#7CFC00", "lemonchiffon": "#FFFACD",
        "lightblue": "#ADD8E6", "lightcoral": "#F08080", "lightcyan": "#E0FFFF",
        "lightgoldenrodyellow": "#FAFAD2", "lightgray": "#D3D3D3", "lightgreen": "#90EE90",
        "lightpink": "#FFB6C1", "lightsalmon": "#FFA07A", "lightseagreen": "#20B2AA",
        "lightskyblue": "#87CEFA", "lightslategray": "#778899", "lightsteelblue": "#B0C4DE",
        "lightyellow": "#FFFFE0", "lime": "#00FF00", "limegreen": "#32CD32",
        "linen": "#FAF0E6", "maroon": "#800000", "mediumaquamarine": "#66CDAA",
        "mediumblue": "#0000CD", "mediumorchid": "#BA55D3", "mediumpurple": "#9370DB",
        "mediumseagreen": "#3CB371", "mediumslateblue": "#7B68EE", "mediumspringgreen": "#00FA9A",
        "mediumturquoise": "#48D1CC", "mediumvioletred": "#C71585", "midnightblue": "#191970",
        "mintcream": "#F5FFFA", "mistyrose": "#FFE4E1", "moccasin": "#FFE4B5",
        "navajowhite": "#FFDEAD", "navy": "#000080", "oldlace": "#FDF5E6",
        "olive": "#808000", "olivedrab": "#6B8E23", "orangered": "#FF4500",
        "orchid": "#DA70D6", "palegoldenrod": "#EEE8AA", "palegreen": "#98FB98",
        "paleturquoise": "#AFEEEE", "palevioletred": "#DB7093", "papayawhip": "#FFEFD5",
        "peachpuff": "#FFDAB9", "peru": "#CD853F", "plum": "#DDA0DD",
        "powderblue": "#B0E0E6", "rosybrown": "#BC8F8F", "royalblue": "#4169E1",
        "saddlebrown": "#8B4513", "salmon": "#FA8072", "sandybrown": "#F4A460",
        "seagreen": "#2E8B57", "seashell": "#FFF5EE", "sienna": "#A0522D",
        "silver": "#C0C0C0", "skyblue": "#87CEEB", "slateblue": "#6A5ACD",
        "slategray": "#708090", "snow": "#FFFAFA", "springgreen": "#00FF7F",
        "steelblue": "#4682B4", "tan": "#D2B48C", "teal": "#008080",
        "thistle": "#D8BFD8", "tomato": "#FF6347", "turquoise": "#40E0D0",
        "violet": "#EE82EE", "wheat": "#F5DEB3", "whitesmoke": "#F5F5F5",
        "yellowgreen": "#9ACD32"
    }
    
    @staticmethod
    def normalize_color(color):
        """将 PlantUML 颜色名称转换为十六进制格式"""
        if not color:
            return None
        color = color.strip()
        
        # 如果已经是十六进制格式
        if color.startswith("#"):
            return color
            
        # 查找颜色映射
        return TextUtils.COLOR_MAP.get(color.lower(), color)
    
    @staticmethod
    def calculate_text_width(text, base_width_per_char=8):
        """
        计算文本在 Draw.io 中的预估宽度。
        中文字符通常需要更多空间。
        """
        if not text:
            return 0
            
        # 移除HTML标签来计算实际文本
        plain_text = re.sub(r'<[^>]+>', '', text)
        
        width = 0
        for char in plain_text:
            if unicodedata.east_asian_width(char) in ('F', 'W'):
                # 全宽字符 (中文、日文、韩文等)
                width += base_width_per_char * 2
            else:
                width += base_width_per_char
                
        return width
    
    @staticmethod
    def auto_node_width(label, min_width=120, max_width=300, padding=20):
        """根据标签内容自动计算节点宽度"""
        text_width = TextUtils.calculate_text_width(label)
        calculated_width = text_width + padding * 2
        return max(min_width, min(calculated_width, max_width))
    
    @staticmethod
    def preprocess(text, base_path=None):
        """
        Preprocesses the PlantUML text:
        1. Process !include directives
        2. Process !define directives
        3. Removes block comments /' ... '/
        4. Removes single line comments starting with '
        5. Removes inline comments (text after ' that is not in a string)
        
        Args:
            text: PlantUML source text
            base_path: Base directory for resolving !include paths
        """
        if not text:
            return ""
        
        # 0. Process preprocessor directives
        text = TextUtils._process_preprocessor(text, base_path)
            
        # 1. Remove block comments
        # Use non-greedy match for content inside /' ... '/
        text = re.sub(r"/'[\s\S]*?'/", "", text)
        
        # 2. Remove single line comments and inline comments
        lines = text.splitlines()
        clean_lines = []
        for line in lines:
            stripped = line.strip()
            # Ignore lines that are just comments
            if stripped.startswith("'"):
                continue
            
            # Handle inline comments (be careful with strings)
            # Simple approach: remove everything after ' if it's not inside quotes
            # This is a basic implementation - a full solution would need proper parsing
            result = TextUtils._remove_inline_comment(stripped)
            if result:
                clean_lines.append(result)
            
        return "\n".join(clean_lines)
    
    @staticmethod
    def _process_preprocessor(text, base_path=None):
        """
        处理 PlantUML 预处理器指令
        支持: !define, !include, !includeurl, !ifdef, !endif
        """
        defines = {}
        lines = text.splitlines()
        result_lines = []
        skip_until_endif = False
        ifdef_stack = []
        
        for line in lines:
            stripped = line.strip()
            
            # 处理 !ifdef / !ifndef / !endif
            if stripped.startswith('!ifdef ') or stripped.startswith('!ifndef '):
                is_ifndef = stripped.startswith('!ifndef ')
                var_name = stripped.split(' ', 1)[1].strip()
                is_defined = var_name in defines
                should_include = (not is_defined) if is_ifndef else is_defined
                ifdef_stack.append(should_include)
                continue
            elif stripped == '!endif':
                if ifdef_stack:
                    ifdef_stack.pop()
                continue
            elif stripped == '!else':
                if ifdef_stack:
                    ifdef_stack[-1] = not ifdef_stack[-1]
                continue
            
            # 检查是否应该跳过当前行
            if ifdef_stack and not all(ifdef_stack):
                continue
            
            # 处理 !define
            if stripped.startswith('!define '):
                parts = stripped[8:].split(' ', 1)
                name = parts[0].strip()
                value = parts[1].strip() if len(parts) > 1 else ""
                defines[name] = value
                logger.debug(f"Defined: {name} = {value}")
                continue
            
            # 处理 !include
            if stripped.startswith('!include '):
                include_path = stripped[9:].strip()
                # 移除可能的引号
                include_path = include_path.strip('"').strip("'")
                
                try:
                    # 解析相对路径
                    if base_path and not os.path.isabs(include_path):
                        include_path = os.path.join(base_path, include_path)
                    
                    if os.path.exists(include_path):
                        with open(include_path, 'r', encoding='utf-8') as f:
                            included_content = f.read()
                            # 递归处理包含的文件
                            included_dir = os.path.dirname(include_path)
                            included_content = TextUtils._process_preprocessor(included_content, included_dir)
                            result_lines.append(included_content)
                        logger.info(f"Included file: {include_path}")
                    else:
                        logger.warning(f"Include file not found: {include_path}")
                except Exception as e:
                    logger.warning(f"Failed to include file {include_path}: {e}")
                continue
            
            # 处理 !includeurl (暂不支持远程 URL)
            if stripped.startswith('!includeurl '):
                logger.warning("!includeurl is not supported yet")
                continue
            
            # 应用变量替换
            processed_line = line
            for name, value in defines.items():
                processed_line = processed_line.replace(name, value)
            
            # 处理内置变量
            import datetime
            processed_line = processed_line.replace('%date%', datetime.date.today().strftime('%Y-%m-%d'))
            processed_line = processed_line.replace('%time%', datetime.datetime.now().strftime('%H:%M:%S'))
            
            result_lines.append(processed_line)
        
        return "\n".join(result_lines)
    
    @staticmethod
    def _remove_inline_comment(line):
        """移除行尾注释，保留字符串中的引号内容"""
        if not line:
            return line
            
        in_string = False
        quote_char = None
        result = []
        i = 0
        
        while i < len(line):
            char = line[i]
            
            # 处理双引号字符串
            if char == '"' and (i == 0 or line[i-1] != '\\'):
                if not in_string:
                    in_string = True
                    quote_char = '"'
                elif quote_char == '"':
                    in_string = False
                    quote_char = None
                result.append(char)
            # 处理单引号 - 在 PlantUML 中单引号是注释符号，不是字符串
            elif char == "'" and not in_string:
                # 找到行尾注释，停止
                break
            else:
                result.append(char)
            i += 1
            
        return ''.join(result).strip()

    @staticmethod
    def format_label(text):
        """
        Converts PlantUML Creole syntax and basic HTML to Draw.io compatible HTML.
        Handles escaping of special characters while preserving supported HTML tags.
        """
        if not text:
            return ""
            
        # 1. Handle Creole Syntax (convert to temporary markers or directly to HTML?)
        # If we convert to HTML first, then escape, we break the HTML.
        # If we escape first, then convert Creole, it works for Creole.
        # But what about input HTML like <b>?
        
        # Strategy:
        # 1. Replace known HTML tags with temporary placeholders.
        # 2. Escape the string.
        # 3. Restore placeholders.
        # 4. Convert Creole to HTML.
        
        # However, PlantUML users might mix them.
        # Let's try a simpler approach: Escape everything, then unescape specific tags.
        
        # 1. Escape everything
        text = html.escape(text, quote=False)
        
        # 2. Unescape supported tags (basic set)
        # We need to be careful. &lt;b&gt; -> <b>
        
        tags_to_restore = [
            r"b", r"i", r"u", r"s", r"font", r"h1", r"br", r"hr",
            r"size", r"color" # PlantUML tags
        ]
        
        for tag in tags_to_restore:
            # Open tag
            # Regex to match &lt;tag attributes...&gt;
            # Note: attributes might contain escaped quotes? 
            # For simplicity, let's match &lt;tag.*?&gt;
            pattern_open = r"&lt;(" + tag + r".*?)&gt;"
            text = re.sub(pattern_open, r"<\1>", text, flags=re.IGNORECASE)
            
            # Close tag
            pattern_close = r"&lt;/(" + tag + r")&gt;"
            text = re.sub(pattern_close, r"</\1>", text, flags=re.IGNORECASE)

        # 3. Handle PlantUML specific tags (now they are real <size> etc)
        # <size:14> -> <font style="font-size: 14px">
        text = re.sub(r"<size:(\d+)>", r'<font style="font-size: \1px">', text)
        text = text.replace("</size>", "</font>")
        
        # <color:red> or <color #FF0000> -> <font color="...">
        text = re.sub(r"<color:?(\s*#?[0-9a-zA-Z]+)>", r'<font color="\1">', text)
        text = text.replace("</color>", "</font>")
        
        # 4. Handle Creole Syntax
        # Bold: **text**
        text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
        # Italic: //text//
        text = re.sub(r"//(.+?)//", r"<i>\1</i>", text)
        # Underline: __text__
        text = re.sub(r"__(.+?)__", r"<u>\1</u>", text)
        # Strike: --text--
        text = re.sub(r"--(.+?)--", r"<s>\1</s>", text)
        # Header: == Title ==
        text = re.sub(r"==\s*(.+?)\s*==", r"<h1>\1</h1>", text)
        
        # 5. Handle Creole lists
        # Bullet list: * item, ** sub-item
        # Number list: # item, ## sub-item
        text = TextUtils._process_creole_lists(text)
        
        # Newlines \n -> <br>
        text = text.replace(r"\n", "<br>")
        
        # 5. Handle hyperlinks [[url label]] or [[url]]
        # 将超链接转换为 Draw.io 支持的 HTML 链接格式
        text = re.sub(
            r'\[\[([^\s\]]+)\s+([^\]]+)\]\]',  # [[url label]]
            r'<a href="\1">\2</a>',
            text
        )
        text = re.sub(
            r'\[\[([^\]]+)\]\]',  # [[url]] without label
            r'<a href="\1">\1</a>',
            text
        )
        
        return text

    @staticmethod
    def _process_creole_lists(text):
        """
        处理 Creole 列表语法
        * item -> bullet list
        ** sub-item -> nested bullet
        # item -> numbered list
        ## sub-item -> nested numbered
        """
        # 确定分隔符 - 支持 <br> 和 \n
        if '<br>' in text:
            lines = text.split('<br>')
            separator = '<br>'
        else:
            lines = text.split('\n')
            separator = '\n'
            
        result = []
        in_list = False
        list_type = None
        number_counter = {}  # 用于跟踪每个层级的编号
        
        for line in lines:
            # 检查是否是列表项
            bullet_match = re.match(r'^(\*+)\s+(.+)$', line.strip())
            number_match = re.match(r'^(#+)\s+(.+)$', line.strip())
            
            if bullet_match:
                level = len(bullet_match.group(1))
                content = bullet_match.group(2)
                indent = '&nbsp;' * ((level - 1) * 4)
                result.append(f"{indent}• {content}")
                in_list = True
                list_type = 'bullet'
            elif number_match:
                level = len(number_match.group(1))
                content = number_match.group(2)
                indent = '&nbsp;' * ((level - 1) * 4)
                # 维护每个层级的计数器
                if level not in number_counter:
                    number_counter[level] = 0
                number_counter[level] += 1
                # 重置更深层级的计数器
                for l in list(number_counter.keys()):
                    if l > level:
                        number_counter[l] = 0
                result.append(f"{indent}{number_counter[level]}. {content}")
                in_list = True
                list_type = 'number'
            else:
                result.append(line)
                if in_list and line.strip():
                    in_list = False
                    # 重置计数器
                    number_counter = {}
        
        return separator.join(result)
