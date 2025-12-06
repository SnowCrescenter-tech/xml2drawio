import re
from .utils import TextUtils

class StyleManager:
    def __init__(self):
        self.styles = {
            "start": "ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor=#d5e8d4;strokeColor=#82b366;",
            "stop": "ellipse;whiteSpace=wrap;html=1;aspect=fixed;strokeWidth=4;fillColor=#f8cecc;strokeColor=#b85450;",
            "end": "shape=mxgraph.flowchart.terminator;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;", 
            "kill": "ellipse;whiteSpace=wrap;html=1;aspect=fixed;strokeWidth=2;fillColor=#f8cecc;strokeColor=#b85450;fontSize=16;fontStyle=1;",
            "activity": "rounded=1;whiteSpace=wrap;html=1;absoluteArcSize=1;arcSize=14;strokeWidth=2;",
            "decision": "rhombus;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;",
            "sync": "rounded=0;whiteSpace=wrap;html=1;fillColor=#000000;strokeColor=#000000;",
            "class": "swimlane;fontStyle=1;align=center;verticalAlign=top;childLayout=stackLayout;horizontal=1;startSize=26;horizontalStack=0;resizeParent=1;resizeParentMax=0;resizeLast=0;collapsible=1;marginBottom=0;html=1;",
            "interface": "shape=rect;html=1;verticalAlign=top;fontStyle=1;whiteSpace=wrap;align=center;",
            "note": "shape=note;whiteSpace=wrap;html=1;backgroundOutline=1;darkOpacity=0.05;fillColor=#ffe6cc;strokeColor=#d79b00;",
            "group": "swimlane;whiteSpace=wrap;html=1;startSize=20;",
            "package": "shape=folder;fontStyle=1;spacingTop=10;tabWidth=40;tabHeight=14;tabPosition=left;html=1;whiteSpace=wrap;",
            "swimlane": "swimlane;whiteSpace=wrap;html=1;startSize=30;horizontal=0;"
        }
        self.global_params = {}
        
        # 边样式类型映射
        self.edge_styles = {
            "-->": {"endArrow": "open"},
            "->": {"endArrow": "classic"},
            "<--": {"startArrow": "open"},
            "<-": {"startArrow": "classic"},
            "--": {"endArrow": "none"},
            "..>": {"dashed": "1", "endArrow": "open"},
            ".>": {"dashed": "1", "endArrow": "classic"},
            "..": {"dashed": "1", "endArrow": "none"},
            "--|>": {"endArrow": "block", "endFill": "0"},
            "..|>": {"dashed": "1", "endArrow": "block", "endFill": "0"},
            "*--": {"startArrow": "diamondThin", "startFill": "1"},
            "--*": {"endArrow": "diamondThin", "endFill": "1"},
            "o--": {"startArrow": "diamondThin", "startFill": "0"},
            "--o": {"endArrow": "diamondThin", "endFill": "0"},
        }

    def get_node_style(self, shape_type, color=None):
        base_style = self.styles.get(shape_type, self.styles["activity"])
        
        # Apply global overrides
        if color:
            # 转换颜色名称为十六进制
            hex_color = TextUtils.normalize_color(color)
            if hex_color:
                base_style += f"fillColor={hex_color};"
        elif "backgroundColor" in self.global_params:
            hex_color = TextUtils.normalize_color(self.global_params['backgroundColor'])
            if hex_color:
                base_style += f"fillColor={hex_color};"

        if "handwritten" in self.global_params and self.global_params["handwritten"].lower() == "true":
            base_style += "comic=1;"
            
        if "shadowing" in self.global_params and self.global_params["shadowing"].lower() == "true":
            base_style += "shadow=1;"
        elif "shadowing" in self.global_params and self.global_params["shadowing"].lower() == "false":
            base_style += "shadow=0;"

        return base_style

    def get_edge_style(self, edge_type="association", modifiers=None):
        """
        获取边的样式
        edge_type: 边的类型或箭头符号
        modifiers: 可选的样式修饰符，如 {'dashed': True, 'color': '#FF0000', 'bold': True}
        """
        style = "edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;"
        
        # 先查找边类型映射
        if edge_type in self.edge_styles:
            for key, value in self.edge_styles[edge_type].items():
                style += f"{key}={value};"
        elif edge_type == "inheritance" or edge_type == "--|>":
            style += "endArrow=block;endFill=0;"
        elif edge_type == "composition" or edge_type == "*--":
            style += "endArrow=diamondThin;endFill=1;"
        elif edge_type == "aggregation" or edge_type == "o--":
            style += "endArrow=diamondThin;endFill=0;"
        elif edge_type == "dependency" or edge_type == "..>":
            style += "dashed=1;endArrow=open;"
        else:
            style += "endArrow=classic;"
        
        # 应用修饰符
        if modifiers:
            if modifiers.get('dashed'):
                style += "dashed=1;"
            if modifiers.get('dotted'):
                style += "dashed=1;dashPattern=1 2;"
            if modifiers.get('bold'):
                style += "strokeWidth=2;"
            if modifiers.get('color'):
                hex_color = TextUtils.normalize_color(modifiers['color'])
                if hex_color:
                    style += f"strokeColor={hex_color};"
            if modifiers.get('hidden'):
                style += "opacity=0;"
                
        return style
    
    def parse_edge_modifiers(self, arrow_text):
        """
        解析 PlantUML 箭头中的样式修饰符
        例如: -[dashed]-> , -[#red,bold]-> , -[dotted,thickness=2]->
        返回: (基础箭头类型, 修饰符字典)
        """
        modifiers = {}
        base_arrow = arrow_text
        
        # 检查是否有修饰符 [...] 
        match = re.search(r'\[([^\]]+)\]', arrow_text)
        if match:
            modifier_str = match.group(1)
            # 移除修饰符部分来获得基础箭头
            base_arrow = re.sub(r'\[[^\]]+\]', '', arrow_text)
            
            # 解析修饰符
            for mod in modifier_str.split(','):
                mod = mod.strip()
                if mod.lower() == 'dashed':
                    modifiers['dashed'] = True
                elif mod.lower() == 'dotted':
                    modifiers['dotted'] = True
                elif mod.lower() == 'bold':
                    modifiers['bold'] = True
                elif mod.lower() == 'hidden':
                    modifiers['hidden'] = True
                elif mod.startswith('#'):
                    modifiers['color'] = mod
                elif '=' in mod:
                    key, value = mod.split('=', 1)
                    modifiers[key.strip()] = value.strip()
        
        return base_arrow, modifiers
        
    def update_skinparam(self, key, value):
        self.global_params[key] = value
        # 这里可以根据 key/value 更新 self.styles
        # 例如: skinparam activityBackgroundColor #red
        
        # 处理特定的 skinparam
        key_lower = key.lower()
        
        # 活动图样式
        if key_lower == 'activitybackgroundcolor':
            hex_color = TextUtils.normalize_color(value)
            if hex_color:
                self.styles['activity'] = self.styles['activity'].replace(
                    'rounded=1;', f'rounded=1;fillColor={hex_color};'
                )
        elif key_lower == 'activitybordercolor':
            hex_color = TextUtils.normalize_color(value)
            if hex_color:
                self.styles['activity'] += f'strokeColor={hex_color};'
                
        # 类图样式
        elif key_lower == 'classbackgroundcolor':
            hex_color = TextUtils.normalize_color(value)
            if hex_color:
                self.styles['class'] += f'fillColor={hex_color};'
        elif key_lower == 'classbordercolor':
            hex_color = TextUtils.normalize_color(value)
            if hex_color:
                self.styles['class'] += f'strokeColor={hex_color};'
                
        # 全局字体设置
        elif key_lower == 'defaultfontname':
            for style_key in self.styles:
                if 'fontFamily=' not in self.styles[style_key]:
                    self.styles[style_key] += f'fontFamily={value};'
        elif key_lower == 'defaultfontsize':
            for style_key in self.styles:
                if 'fontSize=' not in self.styles[style_key]:
                    self.styles[style_key] += f'fontSize={value};'
        elif key_lower == 'defaultfontcolor':
            hex_color = TextUtils.normalize_color(value)
            if hex_color:
                for style_key in self.styles:
                    if 'fontColor=' not in self.styles[style_key]:
                        self.styles[style_key] += f'fontColor={hex_color};'
                        
        # 笔记/注释样式
        elif key_lower == 'notebackgroundcolor':
            hex_color = TextUtils.normalize_color(value)
            if hex_color:
                self.styles['note'] = re.sub(r'fillColor=[^;]+;', f'fillColor={hex_color};', self.styles['note'])
        elif key_lower == 'notebordercolor':
            hex_color = TextUtils.normalize_color(value)
            if hex_color:
                self.styles['note'] = re.sub(r'strokeColor=[^;]+;', f'strokeColor={hex_color};', self.styles['note'])
                
        # 泳道样式
        elif key_lower == 'swimlanebackgroundcolor':
            hex_color = TextUtils.normalize_color(value)
            if hex_color:
                self.styles['swimlane'] += f'fillColor={hex_color};'
        elif key_lower == 'swimlanebordercolor':
            hex_color = TextUtils.normalize_color(value)
            if hex_color:
                self.styles['swimlane'] += f'strokeColor={hex_color};'
                
                # 单色模式
        elif key_lower == 'monochrome':
            if value.lower() == 'true':
                self.global_params['monochrome'] = True
                # 将所有颜色设置为黑白
                for style_key in self.styles:
                    # 如果已有 fillColor，替换为白色
                    if 'fillColor=' in self.styles[style_key]:
                        self.styles[style_key] = re.sub(r'fillColor=[^;]+;', 'fillColor=#ffffff;', self.styles[style_key])
                    else:
                        # 添加 fillColor
                        self.styles[style_key] += 'fillColor=#ffffff;'
                    # 如果已有 strokeColor，替换为黑色
                    if 'strokeColor=' in self.styles[style_key]:
                        self.styles[style_key] = re.sub(r'strokeColor=[^;]+;', 'strokeColor=#000000;', self.styles[style_key])
                    else:
                        self.styles[style_key] += 'strokeColor=#000000;'