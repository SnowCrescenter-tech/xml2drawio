from .core.models import Diagram
from .core.parsers.activity_parser import ActivityParser
from .core.parsers.class_parser import ClassParser
from .core.writers.drawio_writer import DrawioWriter
from .core.styles import StyleManager
from .core.layout import apply_layout

class PlantUMLToDrawio:
    def __init__(self):
        self.diagram = Diagram()
        self.style_manager = StyleManager()
        self.activity_parser = ActivityParser(self.style_manager)
        self.class_parser = ClassParser(self.style_manager)
        self.writer = DrawioWriter()

    def convert(self, puml_text, apply_smart_layout=True):
        """
        转换 PlantUML 到 Draw.io XML
        
        Args:
            puml_text: PlantUML 源文本
            apply_smart_layout: 是否应用智能布局算法 (默认 True)
        """
        # Reset diagram state
        self.diagram = Diagram()
        # Reset style manager state if needed, or create new one
        self.style_manager = StyleManager()
        self.activity_parser.style_manager = self.style_manager
        self.class_parser.style_manager = self.style_manager
        
        # Determine diagram type and parse
        if "class " in puml_text or "interface " in puml_text:
            self.class_parser.parse(puml_text, self.diagram)
        else:
            self.activity_parser.parse(puml_text, self.diagram)
        
        # 应用智能布局
        if apply_smart_layout:
            apply_layout(self.diagram, layout_type='hierarchical')
            
        # Generate XML
        return self.writer.generate_xml(self.diagram)
