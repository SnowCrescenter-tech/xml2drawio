import unittest
import sys
import os

# Add parent directory to path to import plantuml2drawio
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from plantuml2drawio.core.models import Diagram
from plantuml2drawio.core.styles import StyleManager
from plantuml2drawio.core.parsers.class_parser import ClassParser
from plantuml2drawio.core.parsers.activity_parser import ActivityParser
from plantuml2drawio.core.utils import TextUtils

class TestTextUtils(unittest.TestCase):
    """测试 TextUtils 工具类"""
    
    def test_color_normalization(self):
        """测试颜色名称转换"""
        self.assertEqual(TextUtils.normalize_color("red"), "#FF0000")
        self.assertEqual(TextUtils.normalize_color("AliceBlue"), "#F0F8FF")
        self.assertEqual(TextUtils.normalize_color("#FF0000"), "#FF0000")
        self.assertEqual(TextUtils.normalize_color(""), None)
    
    def test_chinese_text_width(self):
        """测试中文字符宽度计算"""
        # 5个英文字符
        english_width = TextUtils.calculate_text_width("Hello")
        # 5个中文字符（每个应该占2倍宽度）
        chinese_width = TextUtils.calculate_text_width("你好世界啊")
        # 中文5字符应该大于英文5字符宽度
        self.assertGreater(chinese_width, english_width)
    
    def test_inline_comment_removal(self):
        """测试行尾注释移除"""
        self.assertEqual(
            TextUtils._remove_inline_comment("start ' this is comment"),
            "start"
        )
        self.assertEqual(
            TextUtils._remove_inline_comment(":Action;"),
            ":Action;"
        )
        # 字符串中的引号应该被保留
        self.assertEqual(
            TextUtils._remove_inline_comment('class "My Class" as MC'),
            'class "My Class" as MC'
        )
    
    def test_hyperlink_parsing(self):
        """测试超链接解析"""
        text = "Click [[http://example.com here]]"
        result = TextUtils.format_label(text)
        self.assertIn('<a href="http://example.com">here</a>', result)
        
        text2 = "Link [[http://example.com]]"
        result2 = TextUtils.format_label(text2)
        self.assertIn('<a href="http://example.com">', result2)

    def test_creole_syntax(self):
        """测试 Creole 语法转换"""
        self.assertIn("<b>bold</b>", TextUtils.format_label("**bold**"))
        self.assertIn("<i>italic</i>", TextUtils.format_label("//italic//"))
        self.assertIn("<u>underline</u>", TextUtils.format_label("__underline__"))
        self.assertIn("<s>strike</s>", TextUtils.format_label("--strike--"))

    def test_preprocessor_define(self):
        """测试预处理器 !define"""
        text = """
        !define ACTIVITY :Activity;
        start
        ACTIVITY
        stop
        """
        result = TextUtils.preprocess(text)
        self.assertIn(":Activity;", result)
        self.assertNotIn("!define", result)
    
    def test_preprocessor_ifdef(self):
        """测试预处理器 !ifdef/!endif"""
        text = """
        !define DEBUG
        !ifdef DEBUG
        :Debug Mode;
        !endif
        :Normal;
        """
        result = TextUtils.preprocess(text)
        self.assertIn(":Debug Mode;", result)
        self.assertIn(":Normal;", result)
        
        text2 = """
        !ifdef UNDEFINED
        :Should not appear;
        !endif
        :Should appear;
        """
        result2 = TextUtils.preprocess(text2)
        self.assertNotIn("Should not appear", result2)
        self.assertIn("Should appear", result2)
    
    def test_creole_lists(self):
        """测试 Creole 列表语法"""
        text = """
        * Item 1
        * Item 2
        # Numbered 1
        # Numbered 2
        """
        result = TextUtils._process_creole_lists(text)
        self.assertIn("•", result)
        self.assertIn("1.", result)
        self.assertIn("2.", result)


class TestStyleManager(unittest.TestCase):
    """测试样式管理器"""
    
    def setUp(self):
        self.style_manager = StyleManager()
    
    def test_edge_modifier_parsing(self):
        """测试边修饰符解析"""
        base, mods = self.style_manager.parse_edge_modifiers("-[dashed]->")
        self.assertEqual(base, "-->")
        self.assertTrue(mods.get('dashed'))
        
        base2, mods2 = self.style_manager.parse_edge_modifiers("-[#red,bold]->")
        self.assertEqual(mods2.get('color'), "#red")
        self.assertTrue(mods2.get('bold'))
    
    def test_edge_style_with_modifiers(self):
        """测试带修饰符的边样式"""
        style = self.style_manager.get_edge_style("-->", {'dashed': True})
        self.assertIn("dashed=1", style)
        
        style2 = self.style_manager.get_edge_style("-->", {'color': 'red'})
        self.assertIn("strokeColor=#FF0000", style2)
    
    def test_skinparam_font_settings(self):
        """测试 skinparam 字体设置"""
        self.style_manager.update_skinparam("defaultFontName", "Arial")
        self.assertIn("fontFamily=Arial", self.style_manager.styles['activity'])
        
        style_manager2 = StyleManager()
        style_manager2.update_skinparam("defaultFontSize", "14")
        self.assertIn("fontSize=14", style_manager2.styles['activity'])
    
    def test_skinparam_colors(self):
        """测试 skinparam 颜色设置"""
        self.style_manager.update_skinparam("activityBackgroundColor", "LightBlue")
        self.assertIn("fillColor=#ADD8E6", self.style_manager.styles['activity'])
        
        self.style_manager.update_skinparam("noteBackgroundColor", "#FFFF00")
        self.assertIn("fillColor=#FFFF00", self.style_manager.styles['note'])
    
    def test_skinparam_monochrome(self):
        """测试单色模式"""
        self.style_manager.update_skinparam("monochrome", "true")
        self.assertTrue(self.style_manager.global_params.get('monochrome'))
        # 所有填充色应该变为白色
        self.assertIn("fillColor=#ffffff", self.style_manager.styles['activity'])


class TestClassParser(unittest.TestCase):
    def setUp(self):
        self.diagram = Diagram()
        self.style_manager = StyleManager()
        self.parser = ClassParser(self.style_manager)

    def test_alias(self):
        text = """
        class "Long Name" as LN
        class Other
        LN --> Other
        """
        self.parser.parse(text, self.diagram)
        
        # Check nodes
        self.assertEqual(len(self.diagram.nodes), 2)
        ln_node = next(n for n in self.diagram.nodes if "Long Name" in n.label)
        other_node = next(n for n in self.diagram.nodes if "Other" in n.label)
        
        # Check edge
        self.assertEqual(len(self.diagram.edges), 1)
        edge = self.diagram.edges[0]
        self.assertEqual(edge.source_id, ln_node.id)
        self.assertEqual(edge.target_id, other_node.id)

    def test_stereotype(self):
        text = """
        class MyClass <<Service>>
        """
        self.parser.parse(text, self.diagram)
        node = self.diagram.nodes[0]
        self.assertIn("&lt;&lt;Service&gt;&gt;", node.label)

    def test_generics(self):
        text = """
        class List<T>
        """
        self.parser.parse(text, self.diagram)
        node = self.diagram.nodes[0]
        self.assertIn("List&lt;T&gt;", node.label)
    
    def test_multiplicity(self):
        """测试多重性标注"""
        text = """
        class Order
        class Product
        Order "1" *-- "many" Product
        """
        self.parser.parse(text, self.diagram)
        self.assertEqual(len(self.diagram.edges), 1)
        edge = self.diagram.edges[0]
        # 多重性应该包含在标签中
        self.assertIn("1", edge.label)


class TestActivityParser(unittest.TestCase):
    def setUp(self):
        self.diagram = Diagram()
        self.style_manager = StyleManager()
        self.parser = ActivityParser(self.style_manager)

    def test_stereotype(self):
        text = """
        :Action <<Stereotype>>;
        """
        self.parser.parse(text, self.diagram)
        node = self.diagram.nodes[0]
        self.assertIn("&lt;&lt;Stereotype&gt;&gt;", node.label)
    
    def test_kill_node(self):
        """测试 kill 节点"""
        text = """
        start
        :Action;
        kill
        """
        self.parser.parse(text, self.diagram)
        # 应该有 start, activity, kill 三个节点
        self.assertEqual(len(self.diagram.nodes), 3)
        kill_node = self.diagram.nodes[-1]
        self.assertEqual(kill_node.shape_type, "kill")
    
    def test_fork_split(self):
        """测试 fork/split"""
        text = """
        start
        fork
        :A;
        fork again
        :B;
        end fork
        stop
        """
        self.parser.parse(text, self.diagram)
        # 检查是否有同步条
        sync_nodes = [n for n in self.diagram.nodes if n.shape_type == "sync"]
        self.assertEqual(len(sync_nodes), 2)  # 开始和结束同步条
    
    def test_chinese_label_width(self):
        """测试中文标签自动宽度"""
        text = """
        :这是一个很长的中文活动节点描述;
        """
        self.parser.parse(text, self.diagram)
        node = self.diagram.nodes[0]
        # 中文节点应该有更大的宽度
        self.assertGreater(node.width, 120)


if __name__ == '__main__':
    unittest.main()
