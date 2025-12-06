import re
import html
import logging
from ..models import Diagram, Node, Edge
from ..utils import TextUtils
from ..patterns import Patterns

logger = logging.getLogger(__name__)

class ClassParser:
    def __init__(self, style_manager):
        self.style_manager = style_manager
        self.x_pos = 40
        self.y_pos = 40
        self.node_map = {}
        self.alias_map = {}
        self.diagram = None
        self.parent_stack = ["1"]

    def parse(self, text, diagram: Diagram):
        self.diagram = diagram
        self.x_pos = 40
        self.y_pos = 40
        self.node_map = {}
        self.alias_map = {}
        self.parent_stack = ["1"]
        
        # Preprocess text
        clean_text = TextUtils.preprocess(text)
        lines = clean_text.splitlines()
        
        current_class = None
        class_members = {} 
        
        # Note state
        in_note = False
        note_content = []
        note_target = None
        note_position = "right"

        for line in lines:
            line = line.strip()
            if not line: continue

            try:
                if in_note:
                    if line == "end note":
                        in_note = False
                        self.add_note("\n".join(note_content), note_target, note_position)
                        note_content = []
                        note_target = None
                    else:
                        note_content.append(line)
                    continue

                if line == "}":
                    if current_class:
                        current_class = None
                    elif len(self.parent_stack) > 1:
                        self.parent_stack.pop()
                    continue

                if line.startswith("skinparam"):
                    self.parse_skinparam(line)
                    continue
                
                # Note parsing
                if line.startswith("note"):
                    # Check for single line: note left of X : content
                    if ":" in line:
                        parts = line.split(":", 1)
                        meta = parts[0].strip()
                        content = parts[1].strip()
                        
                        match = Patterns.NOTE_SINGLE.search(meta)
                        if match:
                            position = match.group(1)
                            target_name = match.group(2)
                            self.add_note(content, target_name, position)
                        continue
                    else:
                        # Start multi-line
                        match = Patterns.NOTE_SINGLE.search(line)
                        if match:
                            in_note = True
                            note_position = match.group(1)
                            note_target = match.group(2)
                            note_content = []
                        continue

                match_package = Patterns.PACKAGE.search(line)
                if match_package:
                    type_str, name = match_package.groups()
                    self.parse_package(name, type_str)
                    continue

                # Check for relation first (to avoid confusing "ClassA -- ClassB" with class def if not careful, though class def usually has keyword)
                match_rel = Patterns.RELATION.search(line)
                if match_rel:
                    src_q, src_s, src_mult, arrow, dst_mult, dst_q, dst_s, label = match_rel.groups()
                    src = src_q if src_q else src_s
                    dst = dst_q if dst_q else dst_s
                    label = label if label else ""
                    
                    # Resolve aliases
                    src_key = self.alias_map.get(src, src)
                    dst_key = self.alias_map.get(dst, dst)
                    
                    if src_key not in self.node_map:
                        self.add_node(src_key, "class")
                    if dst_key not in self.node_map:
                        self.add_node(dst_key, "class")
                        
                    self.add_edge(self.node_map[src_key], self.node_map[dst_key], label, arrow, src_mult, dst_mult)
                    continue

                match_class = Patterns.CLASS_DEF.search(line)
                if match_class:
                    type_str, name_q, name_s, alias, stereotype = match_class.groups()
                    name = name_q if name_q else name_s
                    
                    if alias:
                        self.alias_map[alias] = name
                    
                    current_class = name
                    if name not in self.node_map:
                        shape = "interface" if "interface" in type_str else "class"
                        self.add_node(name, shape, width=160, height=80, stereotype=stereotype)
                        class_members[name] = []
                    continue

                if current_class:
                    display_line = self.parse_member(line)
                    class_members[current_class].append(display_line)
                    continue
                    
            except Exception as e:
                logger.warning(f"Failed to parse line: {line}, error: {e}")
                continue

        # Update labels with members
        for node in self.diagram.nodes:
            name = node.label 
            # We need to strip HTML tags to find the key in class_members if we formatted the label
            # But here node.label is what we passed to add_node.
            # In add_node we format it.
            # So we should store the raw name in node_map or a separate map.
            # Actually, node_map maps raw name to ID.
            # We can iterate node_map.
            pass
            
        # Re-iterate node_map to update members
        for name, node_id in self.node_map.items():
            if name in class_members and class_members[name]:
                node = next((n for n in self.diagram.nodes if n.id == node_id), None)
                if node:
                    hr = "<hr size='1'/>"
                    members_html = "<br>".join(class_members[name])
                    # Keep the original formatted label (which is just the name usually)
                    # But wait, add_node formats the label.
                    # If name was "MyClass", label is "MyClass".
                    # If name was "**MyClass**", label is "<b>MyClass</b>".
                    # But the key in class_members is the raw name from regex group.
                    
                    # We want to append members to the existing label.
                    node.label = f"{node.label}{hr}<div style='text-align:left;padding-left:4px;'>{members_html}</div>"

    def add_node(self, label, shape_type, width=120, height=60, stereotype=None):
        node_id = self.diagram.generate_id()
        style = self.style_manager.get_node_style(shape_type)
        
        formatted_label = TextUtils.format_label(label)
        if stereotype:
            formatted_label = f"&lt;&lt;{stereotype}&gt;&gt;<br><b>{formatted_label}</b>"
        
        current_parent_id = self.parent_stack[-1]
        
        if current_parent_id != "1":
            parent_node = next((n for n in self.diagram.nodes if n.id == current_parent_id), None)
            if parent_node:
                rel_x = self.x_pos - parent_node.x
                rel_y = self.y_pos - parent_node.y
                if rel_x < 0: rel_x = 10
                if rel_y < 0: rel_y = 10
                
                node = Node(node_id, formatted_label, shape_type, rel_x, rel_y, width, height, style)
                node.parent_id = current_parent_id
            else:
                node = Node(node_id, formatted_label, shape_type, self.x_pos, self.y_pos, width, height, style)
        else:
            node = Node(node_id, formatted_label, shape_type, self.x_pos, self.y_pos, width, height, style)
            
        self.diagram.add_node(node)
        self.node_map[label] = node_id
        
        # Grid layout logic
        self.x_pos += 220
        if self.x_pos > 800:
            self.x_pos = 40
            self.y_pos += 150
        return node_id

    def add_edge(self, source_id, target_id, label="", edge_type="association", src_mult=None, dst_mult=None):
        edge_id = self.diagram.generate_id()
        
        # 解析边样式修饰符
        base_type, modifiers = self.style_manager.parse_edge_modifiers(edge_type)
        style = self.style_manager.get_edge_style(base_type, modifiers)
        
        # Handle label direction < or >
        # "label >" means label is closer to target? Or just an arrow in label?
        # PlantUML uses it to indicate reading direction.
        # Draw.io doesn't support this natively in the same way, but we can just strip it for now
        # or append an arrow to the label.
        
        if label.strip().endswith(">"):
            label = label.strip()[:-1].strip() + " ▶"
        elif label.strip().startswith("<"):
            label = "◀ " + label.strip()[1:].strip()
            
        formatted_label = TextUtils.format_label(label)
        
        # Add multiplicity to label if present
        # Draw.io supports labels on ends (sourceLabel, targetLabel).
        # But our Edge model might only support one label?
        # Let's check Edge model.
        # If Edge model only has one label, we might need to append to main label or update Edge model.
        # For now, let's append to main label: "src_mult ... label ... dst_mult"
        # Or better, use Draw.io's edge labels if we can.
        # But Edge class probably just takes one label.
        
        full_label = formatted_label
        if src_mult or dst_mult:
            # This is a hack. Ideally we want separate labels.
            # But for now:
            s = src_mult if src_mult else ""
            d = dst_mult if dst_mult else ""
            # We can't easily position them at ends without changing Edge model to support multiple labels
            # or using specific Draw.io XML attributes (labelPosition).
            # Let's just add them to the text for now.
            if s and d:
                full_label = f"{s} ── {full_label} ── {d}"
            elif s:
                full_label = f"{s} ── {full_label}"
            elif d:
                full_label = f"{full_label} ── {d}"
        
        edge = Edge(edge_id, source_id, target_id, full_label, style)
        self.diagram.add_edge(edge)

    def add_note(self, content, target_name, position="right"):
        note_id = self.diagram.generate_id()
        style = self.style_manager.get_node_style("note")
        
        # Default position (will be adjusted if target exists)
        x, y = self.x_pos, self.y_pos
        
        target_node = None
        if target_name and target_name in self.node_map:
            target_id = self.node_map[target_name]
            target_node = next((n for n in self.diagram.nodes if n.id == target_id), None)
            
        if target_node:
            if position == "right":
                x = target_node.x + target_node.width + 20
                y = target_node.y
            elif position == "left":
                x = target_node.x - 100 - 20 # Note width approx 100
                y = target_node.y
            elif position == "top":
                x = target_node.x
                y = target_node.y - 60 - 20
            elif position == "bottom":
                x = target_node.x
                y = target_node.y + target_node.height + 20
        
        node = Node(note_id, html.escape(content), "note", x, y, 100, 60, style)
        self.diagram.add_node(node)
        
        if target_node:
            edge_id = self.diagram.generate_id()
            edge_style = "edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;dashed=1;endArrow=none;"
            edge = Edge(edge_id, note_id, target_node.id, "", edge_style)
            self.diagram.add_edge(edge)

    def parse_package(self, name, type_str):
        package_id = self.diagram.generate_id()
        style = self.style_manager.get_node_style("package")
        
        width = 400
        height = 300
        
        # Calculate relative position
        x = self.x_pos
        y = self.y_pos
        parent_id = self.parent_stack[-1]
        
        if parent_id != "1":
             parent_node = next((n for n in self.diagram.nodes if n.id == parent_id), None)
             if parent_node:
                 x = self.x_pos - parent_node.x
                 y = self.y_pos - parent_node.y
                 if x < 0: x = 10
                 if y < 0: y = 10
        
        node = Node(package_id, html.escape(name), "package", x, y, width, height, style)
        if parent_id != "1":
            node.parent_id = parent_id
            
        self.diagram.add_node(node)
        self.parent_stack.append(package_id)
        
        # Indent
        self.x_pos += 20
        self.y_pos += 40

    def parse_skinparam(self, line):
        parts = line.strip().split()
        if len(parts) >= 3:
            key = parts[1]
            value = " ".join(parts[2:])
            self.style_manager.update_skinparam(key, value)

    def parse_member(self, line):
        visibility_map = {
            "+": "+",
            "-": "-",
            "#": "#",
            "~": "~"
        }
        
        vis = ""
        if line and line[0] in visibility_map:
            vis = visibility_map[line[0]]
            line = line[1:].strip()
            
        is_static = "{static}" in line
        is_abstract = "{abstract}" in line
        
        line = line.replace("{static}", "").replace("{abstract}", "").strip()
        
        # Use TextUtils to format the name/type
        formatted = TextUtils.format_label(line)
        
        if is_static:
            formatted = f"<u>{formatted}</u>"
        if is_abstract:
            formatted = f"<i>{formatted}</i>"
            
        return f"{vis} {formatted}"
