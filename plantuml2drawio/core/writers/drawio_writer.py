import time
import html
from ..models import Diagram

class DrawioWriter:
    def __init__(self):
        pass
    
    @staticmethod
    def escape_xml_attr(value):
        """
        转义 XML 属性值中的特殊字符
        在 Draw.io 中，value 属性支持 HTML，但需要对 < > & " 进行转义
        换行符需要转换为 HTML 的 <br> 标签（然后再转义）
        """
        if not value:
            return ""
        # 先将换行符转换为 HTML 换行标签
        value = str(value).replace('\n', '<br/>')
        # 使用 html.escape 转义 < > & "
        # 注意：Draw.io 会解析这些转义后的 HTML
        return html.escape(value, quote=True)

    def generate_xml(self, diagram: Diagram):
        header = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<mxfile host="Electron" modified="{}" agent="PythonConverter" version="21.0.0" type="device">'.format(time.strftime("%Y-%m-%dT%H:%M:%S")),
            '<diagram id="diagram_1" name="Page-1">',
            '<mxGraphModel dx="1000" dy="1000" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="827" pageHeight="1169" math="0" shadow="0">',
            '<root>',
            '<mxCell id="0"/>',
            '<mxCell id="1" parent="0"/>'
        ]
        
        body = []
        for node in diagram.nodes:
            # 转义 label 中的特殊字符
            escaped_label = self.escape_xml_attr(node.label)
            body.append(f'<mxCell id="{node.id}" value="{escaped_label}" style="{node.style}" vertex="1" parent="{node.parent_id}">')
            body.append(f'<mxGeometry x="{node.x}" y="{node.y}" width="{node.width}" height="{node.height}" as="geometry"/>')
            body.append('</mxCell>')
            
        for edge in diagram.edges:
            style = edge.style
            # Append exit/entry points to style if they exist and aren't already there
            if edge.exit_point and "exitX" not in style:
                style += f"exitX={edge.exit_point['x']};exitY={edge.exit_point['y']};"
            if edge.entry_point and "entryX" not in style:
                style += f"entryX={edge.entry_point['x']};entryY={edge.entry_point['y']};"

            # 转义 label 中的特殊字符
            escaped_label = self.escape_xml_attr(edge.label)
            body.append(f'<mxCell id="{edge.id}" value="{escaped_label}" style="{style}" edge="1" parent="1" source="{edge.source_id}" target="{edge.target_id}">')
            body.append('<mxGeometry relative="1" as="geometry"/>')
            body.append('</mxCell>')
            
        footer = ['</root>', '</mxGraphModel>', '</diagram>', '</mxfile>']
        
        return "\n".join(header + body + footer)
