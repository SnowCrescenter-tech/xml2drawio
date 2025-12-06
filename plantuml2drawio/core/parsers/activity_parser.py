import re
import html
import logging
from ..models import Diagram, Node, Edge
from .common import LineReader
from ..utils import TextUtils
from ..patterns import Patterns

logger = logging.getLogger(__name__)

class ActivityParser:
    def __init__(self, style_manager):
        self.style_manager = style_manager
        self.x_pos = 200
        self.y_pos = 40
        self.node_map = {}
        self.diagram = None
        self.current_swimlane_id = "1"
        self.swimlanes = {}
        self.parent_stack = ["1"]

    def parse(self, text, diagram: Diagram):
        self.diagram = diagram
        self.x_pos = 200
        self.y_pos = 40
        self.node_map = {}
        self.current_swimlane_id = "1"
        self.swimlanes = {}
        self.parent_stack = ["1"]

        # Preprocess text using TextUtils
        clean_text = TextUtils.preprocess(text)
        clean_lines = clean_text.splitlines()
        
        reader = LineReader(clean_lines)
        self.parse_flow(reader, previous_nodes=[])
        
        # 后处理：调整泳道大小
        self._adjust_swimlane_sizes()
    
    def _adjust_swimlane_sizes(self):
        """根据内部节点自动调整泳道大小"""
        for name, swimlane_node in self.swimlanes.items():
            # 找到所有属于此泳道的子节点
            child_nodes = [n for n in self.diagram.nodes if n.parent_id == swimlane_node.id]
            
            if not child_nodes:
                # 如果没有子节点，使用默认大小
                swimlane_node.width = 300
                swimlane_node.height = 200
                continue
            
            # 计算边界
            max_x = 0
            max_y = 0
            
            for child in child_nodes:
                right = child.x + child.width
                bottom = child.y + child.height
                if right > max_x:
                    max_x = right
                if bottom > max_y:
                    max_y = bottom
            
            # 添加边距
            padding = 40
            swimlane_node.width = max(300, max_x + padding)
            swimlane_node.height = max(200, max_y + padding)

    def add_node(self, label, shape_type, width=120, height=60, color=None, stereotype=None):
        node_id = self.diagram.generate_id()
        style = self.style_manager.get_node_style(shape_type, color)
        
        # Format label
        formatted_label = TextUtils.format_label(label)
        if stereotype:
            formatted_label = f"&lt;&lt;{stereotype}&gt;&gt;<br>{formatted_label}"
        
        # 自动计算节点宽度（针对活动节点）
        if shape_type == "activity":
            width = TextUtils.auto_node_width(label, min_width=120, max_width=300)
        
        current_parent_id = self.parent_stack[-1]
        
        if current_parent_id != "1":
            # Inside container (swimlane or group)
            # Calculate relative coordinates
            # We need to find the parent node to get its absolute position?
            # Actually, if we are adding to a parent, the x,y should be relative to parent's top-left.
            # But our x_pos, y_pos are global?
            # If they are global, we need to subtract parent's x,y.
            
            parent_node = next((n for n in self.diagram.nodes if n.id == current_parent_id), None)
            if parent_node:
                rel_x = self.x_pos - parent_node.x
                rel_y = self.y_pos - parent_node.y
                
                # Ensure non-negative relative coordinates (basic safety)
                if rel_x < 0: rel_x = 10
                if rel_y < 0: rel_y = 10
                
                node = Node(node_id, formatted_label, shape_type, rel_x, rel_y, width, height, style)
                node.parent_id = current_parent_id
            else:
                # Fallback if parent not found (should not happen)
                node = Node(node_id, formatted_label, shape_type, self.x_pos, self.y_pos, width, height, style)
        else:
            node = Node(node_id, formatted_label, shape_type, self.x_pos, self.y_pos, width, height, style)
            
        self.diagram.add_node(node)
        self.y_pos += height + 40
        return node_id

    def add_edge(self, source_id, target_id, label="", exit_point=None, entry_point=None):
        edge_id = self.diagram.generate_id()
        style = self.style_manager.get_edge_style("association")
        
        # Format label
        formatted_label = TextUtils.format_label(label)
        
        edge = Edge(edge_id, source_id, target_id, formatted_label, style, exit_point, entry_point)
        self.diagram.add_edge(edge)

    def parse_flow(self, reader, previous_nodes, initial_connection_config=None):
        current_previous = previous_nodes
        current_config = initial_connection_config
        
        while reader.has_next():
            line = reader.peek()
            
            if line.startswith("else") or line.startswith("elseif") or line == "endif" or \
               line.startswith("endwhile") or line.startswith("repeat while") or \
               line.startswith("case") or line == "endswitch" or \
               line == "fork again" or line == "end fork" or \
               line == "split again" or line == "end split":
                return current_previous
            
            reader.next() 
            
            created_node_id = None
            
            try:
                # 1. Start
                if line == "start":
                    created_node_id = self.add_node("Start", "start", 40, 40)
                
                # 2. Stop/End
                elif line in ["stop", "end"]:
                    created_node_id = self.add_node("End", "stop", 40, 40)
                    self.connect_nodes(current_previous, created_node_id, current_config)
                    current_previous = [] 
                    current_config = None
                    continue

                # 3. Activity
                elif line.startswith(":") and (line.endswith(";") or line.endswith("]")):
                    content = line[1:-1]
                    color = None
                    stereotype = None
                    
                    # Check for stereotype
                    match_stereo = Patterns.STEREOTYPE.search(content)
                    if match_stereo:
                        stereotype = match_stereo.group(1)
                        content = content.replace(match_stereo.group(0), "")
                    
                    label = content
                    if "#" in content:
                        parts = content.split("#")
                        label = parts[0].strip()
                        color = "#" + parts[1].strip().split(";")[0]
                    
                    created_node_id = self.add_node(label, "activity", 120, 60, color=color, stereotype=stereotype)
                
                # 4. Decision (If)
                elif line.startswith("if"):
                    decision_id, end_nodes = self.parse_if(line, reader, current_previous, current_config)
                    current_previous = end_nodes
                    current_config = None
                    continue
                
                # 5. While Loop
                elif line.startswith("while"):
                    decision_id, end_nodes, next_config = self.parse_while(line, reader, current_previous, current_config)
                    current_previous = end_nodes
                    current_config = next_config
                    continue

                # 6. Repeat Loop
                elif line == "repeat":
                    decision_id, end_nodes, next_config = self.parse_repeat(reader, current_previous, current_config)
                    current_previous = end_nodes
                    current_config = next_config
                    continue

                # 7. Switch
                elif line.startswith("switch"):
                    decision_id, end_nodes = self.parse_switch(line, reader, current_previous, current_config)
                    current_previous = end_nodes
                    current_config = None
                    continue

                # 8. Fork/Split
                elif line == "fork" or line == "split":
                    end_sync_id, end_nodes = self.parse_fork(line, reader, current_previous, current_config)
                    current_previous = end_nodes
                    current_config = None
                    continue
                
                elif line == "detach":
                    current_previous = []
                    current_config = None
                    continue
                
                # 9.5 Kill node
                elif line == "kill":
                    created_node_id = self.add_node("X", "kill", 40, 40)
                    self.connect_nodes(current_previous, created_node_id, current_config)
                    current_previous = []
                    current_config = None
                    continue

                # 9. Swimlane
                elif line.startswith("|"):
                    self.parse_swimlane(line)
                    continue

                # 10. Partition/Group
                elif line.startswith("partition") or line.startswith("group"):
                    self.parse_group(line, reader)
                    continue
                    
                # 11. End Group
                elif line == "}":
                    if len(self.parent_stack) > 1:
                        self.parent_stack.pop()
                    continue
                    
                # 12. Note
                elif line.startswith("note"):
                    self.parse_note(line, reader, current_previous)
                    continue
                    
                # 13. Special End (Circle X)
                elif line == "end":
                     created_node_id = self.add_node("End", "end", 40, 40)
                     self.connect_nodes(current_previous, created_node_id, current_config)
                     current_previous = []
                     current_config = None
                     continue

                # 14. Skinparam
                elif line.startswith("skinparam"):
                    self.parse_skinparam(line)
                    continue

                if created_node_id:
                    self.connect_nodes(current_previous, created_node_id, current_config)
                    current_previous = [created_node_id]
                    current_config = None
                    
            except Exception as e:
                logger.warning(f"Failed to parse line: {line}, error: {e}")
                continue
        
        return current_previous

    def parse_group(self, line, reader):
        name = "Group"
        stereotype = None
        
        # Check for stereotype
        match_stereo = Patterns.STEREOTYPE.search(line)
        if match_stereo:
            stereotype = match_stereo.group(1)
            line = line.replace(match_stereo.group(0), "")
            
        match = Patterns.PARTITION.search(line)
        if match:
            name = match.group(1)
            
        if stereotype:
            name = f"&lt;&lt;{stereotype}&gt;&gt; {name}"
            
        group_id = self.diagram.generate_id()
        style = self.style_manager.get_node_style("group")
        
        width = 300
        height = 500 
        
        # Calculate relative position if inside another container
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
        
        node = Node(group_id, html.escape(name), "group", x, y, width, height, style)
        if parent_id != "1":
            node.parent_id = parent_id
            
        self.diagram.add_node(node)
        self.parent_stack.append(group_id)
        
        # Indent for content inside group
        self.x_pos += 20
        self.y_pos += 40

    def parse_note(self, line, reader, previous_nodes):
        content = ""
        position = "right" 
        
        if "right" in line: position = "right"
        elif "left" in line: position = "left"
        elif "top" in line: position = "top"
        elif "bottom" in line: position = "bottom"
        
        if ":" in line:
            content = line.split(":", 1)[1].strip()
        else:
            lines = []
            while reader.has_next():
                l = reader.next()
                if l == "end note":
                    break
                lines.append(l)
            content = "\n".join(lines)
            
        note_id = self.add_node(content, "note", 100, 60)
        
        if previous_nodes:
            target_id = previous_nodes[-1]
            edge_id = self.diagram.generate_id()
            style = "edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;dashed=1;endArrow=none;"
            edge = Edge(edge_id, note_id, target_id, "", style)
            self.diagram.add_edge(edge)
            
            target_node = next((n for n in self.diagram.nodes if n.id == target_id), None)
            note_node = next((n for n in self.diagram.nodes if n.id == note_id), None)
            
            if target_node and note_node:
                if position == "right":
                    note_node.x = target_node.x + target_node.width + 20
                    note_node.y = target_node.y
                elif position == "left":
                    note_node.x = target_node.x - note_node.width - 20
                    note_node.y = target_node.y
                elif position == "top":
                    note_node.x = target_node.x
                    note_node.y = target_node.y - note_node.height - 20
                elif position == "bottom":
                    note_node.x = target_node.x
                    note_node.y = target_node.y + target_node.height + 20

    def parse_if(self, if_line, reader, previous_nodes, config):
        # 1. Initial IF
        condition = "Condition"
        then_label = ""
        
        match_cond = Patterns.IF.search(if_line)
        if match_cond: condition = match_cond.group(1)
        
        match_then = Patterns.THEN.search(if_line)
        if match_then: then_label = match_then.group(1)
        
        decision_id = self.add_node(condition, "decision", 80, 80)
        self.connect_nodes(previous_nodes, decision_id, config)
        
        # Save state for layout
        base_x = self.x_pos
        current_decision_id = decision_id
        all_end_nodes = []
        
        # 2. THEN Block (Vertical)
        then_config = {'label': then_label, 'exit_point': {'x': 0.5, 'y': 1}}
        then_end_nodes = self.parse_flow(reader, [decision_id], initial_connection_config=then_config)
        all_end_nodes.extend(then_end_nodes)
        
        max_y = self.y_pos
        
        # 3. ELSEIF Blocks
        while reader.peek() and reader.peek().startswith("elseif"):
            elseif_line = reader.next()
            
            # Find Y of current decision node to align the next diamond
            decision_node = next((n for n in self.diagram.nodes if n.id == current_decision_id), None)
            if decision_node:
                self.y_pos = decision_node.y
            
            self.x_pos += 200 # Shift right
            
            # Parse condition
            cond_label = ""
            match_cond = Patterns.ELSEIF.search(elseif_line)
            if match_cond: cond_label = match_cond.group(1)
            
            then_label = ""
            match_then = Patterns.THEN.search(elseif_line)
            if match_then: then_label = match_then.group(1)
            
            # Create new decision node
            new_decision_id = self.add_node(cond_label, "decision", 80, 80)
            
            # Connect previous decision (No branch) to this one
            self.add_edge(current_decision_id, new_decision_id, label="", exit_point={'x': 1, 'y': 0.5}, entry_point={'x': 0, 'y': 0.5})
            
            current_decision_id = new_decision_id
            
            # Parse the THEN block for this elseif
            then_config = {'label': then_label, 'exit_point': {'x': 0.5, 'y': 1}}
            branch_end_nodes = self.parse_flow(reader, [current_decision_id], initial_connection_config=then_config)
            all_end_nodes.extend(branch_end_nodes)
            
            max_y = max(max_y, self.y_pos)

        # 4. ELSE Block
        if reader.peek() and reader.peek().startswith("else"):
            else_line = reader.next()
            else_label = ""
            match_else = Patterns.ELSE.search(else_line)
            if match_else: else_label = match_else.group(1)
            
            # Layout shift
            decision_node = next((n for n in self.diagram.nodes if n.id == current_decision_id), None)
            if decision_node:
                self.y_pos = decision_node.y
            self.x_pos += 200
            
            else_config = {'label': else_label, 'exit_point': {'x': 1, 'y': 0.5}}
            else_end_nodes = self.parse_flow(reader, [current_decision_id], initial_connection_config=else_config)
            all_end_nodes.extend(else_end_nodes)
            
            max_y = max(max_y, self.y_pos)
        else:
            # No final else, so the last decision node's "No" path exits the structure
            all_end_nodes.append(current_decision_id)

        # Restore X and Y
        self.x_pos = base_x
        self.y_pos = max_y

        if reader.peek() == "endif":
            reader.next()
            
        return decision_id, all_end_nodes

    def parse_while(self, while_line, reader, previous_nodes, config):
        condition = "Loop"
        label_in = ""
        match_cond = Patterns.WHILE.search(while_line)
        if match_cond: condition = match_cond.group(1)
        match_label = Patterns.WHILE_IS.search(while_line)
        if match_label: label_in = match_label.group(1)
        
        decision_id = self.add_node(condition, "decision", 80, 80)
        self.connect_nodes(previous_nodes, decision_id, config)
        
        # Body
        body_config = {'label': label_in, 'exit_point': {'x': 0.5, 'y': 1}}
        body_end_nodes = self.parse_flow(reader, [decision_id], initial_connection_config=body_config)
        
        # Loop back
        for end_node in body_end_nodes:
             self.add_edge(end_node, decision_id, label="", exit_point={'x': 0, 'y': 0.5}, entry_point={'x': 0, 'y': 0.5})
        
        # Endwhile
        next_config = None
        if reader.peek() and reader.peek().startswith("endwhile"):
            endwhile_line = reader.next()
            label_out = ""
            match_out = Patterns.ENDWHILE.search(endwhile_line)
            if match_out: label_out = match_out.group(1)
            
            next_config = {'label': label_out, 'exit_point': {'x': 1, 'y': 0.5}}
        
        return decision_id, [decision_id], next_config

    def parse_repeat(self, reader, previous_nodes, config):
        # Create a merge node (diamond) for the start of repeat
        merge_id = self.add_node("", "decision", 40, 40) # Small diamond
        self.connect_nodes(previous_nodes, merge_id, config)
        
        # Body
        body_end_nodes = self.parse_flow(reader, [merge_id])
        
        # Repeat while
        next_config = None
        if reader.peek() and reader.peek().startswith("repeat while"):
            rw_line = reader.next()
            condition = "Repeat?"
            label_yes = "yes"
            
            match_cond = Patterns.REPEAT_WHILE.search(rw_line)
            if match_cond: condition = match_cond.group(1)
            
            match_is = Patterns.REPEAT_IS.search(rw_line)
            if match_is: label_yes = match_is.group(1)
            
            # Create Decision
            decision_id = self.add_node(condition, "decision", 80, 80)
            self.connect_nodes(body_end_nodes, decision_id)
            
            # Yes -> Loop back to merge_id
            self.add_edge(decision_id, merge_id, label=label_yes, exit_point={'x': 1, 'y': 0.5}, entry_point={'x': 1, 'y': 0.5})
            
            # No -> Continue
            next_config = {'label': "", 'exit_point': {'x': 0.5, 'y': 1}}
            return decision_id, [decision_id], next_config
            
        return merge_id, body_end_nodes, None

    def parse_switch(self, switch_line, reader, previous_nodes, config):
        condition = "Switch"
        match_cond = Patterns.SWITCH.search(switch_line)
        if match_cond: condition = match_cond.group(1)
        
        decision_id = self.add_node(condition, "decision", 80, 80)
        self.connect_nodes(previous_nodes, decision_id, config)
        
        base_x = self.x_pos
        start_y = self.y_pos
        
        all_end_nodes = []
        max_y = self.y_pos
        
        case_count = 0
        
        while reader.peek() and reader.peek().startswith("case"):
            case_line = reader.next()
            case_label = ""
            match_case = Patterns.CASE.search(case_line)
            if match_case: case_label = match_case.group(1)
            
            # Layout
            if case_count > 0:
                self.x_pos += 200
            
            self.y_pos = start_y
            
            # Connect
            case_config = {'label': case_label, 'exit_point': {'x': 0.5, 'y': 1}} 
            
            case_end_nodes = self.parse_flow(reader, [decision_id], initial_connection_config=case_config)
            all_end_nodes.extend(case_end_nodes)
            
            max_y = max(max_y, self.y_pos)
            case_count += 1
            
        if reader.peek() == "endswitch":
            reader.next()
            
        self.x_pos = base_x
        self.y_pos = max_y
        
        return decision_id, all_end_nodes

    def parse_fork(self, start_line, reader, previous_nodes, config):
        # Create start sync bar
        start_sync_id = self.add_node("", "sync", 100, 6)
        self.connect_nodes(previous_nodes, start_sync_id, config)
        
        base_x = self.x_pos
        start_y = self.y_pos
        
        all_branch_end_nodes = []
        max_y = self.y_pos
        
        branch_count = 0
        
        # Determine keywords
        separator = "fork again" if start_line == "fork" else "split again"
        terminator = "end fork" if start_line == "fork" else "end split"
        
        while True:
            # Layout
            if branch_count > 0:
                self.x_pos += 150 # Spacing for parallel branches
            
            self.y_pos = start_y
            
            # Parse branch
            branch_end_nodes = self.parse_flow(reader, [start_sync_id])
            all_branch_end_nodes.extend(branch_end_nodes)
            
            max_y = max(max_y, self.y_pos)
            branch_count += 1
            
            next_line = reader.peek()
            if next_line == separator:
                reader.next()
                continue
            elif next_line == terminator:
                reader.next()
                break
            else:
                # Should not happen if syntax is correct, but break to avoid infinite loop
                break
        
        # Create end sync bar
        self.x_pos = base_x 
        self.y_pos = max_y + 40
        end_sync_id = self.add_node("", "sync", 100, 6)
        
        # Connect all branches to end sync
        for node_id in all_branch_end_nodes:
            self.add_edge(node_id, end_sync_id)
            
        return end_sync_id, [end_sync_id]

    def connect_nodes(self, source_ids, target_id, config=None):
        if not source_ids: return
        
        for sid in source_ids:
            label = ""
            exit_point = None
            entry_point = None
            
            if config:
                label = config.get('label', "")
                exit_point = config.get('exit_point')
                entry_point = config.get('entry_point')
            
            self.add_edge(sid, target_id, label=label, exit_point=exit_point, entry_point=entry_point)

    def parse_swimlane(self, line):
        # Syntax: |Name| or |<color>Name|
        content = line.strip("|")
        
        # Handle color (e.g., <#red>Name)
        color = None
        name = content
        if "<" in content and ">" in content:
            match = Patterns.SWIMLANE.search(content)
            if match:
                color_str = match.group(1)
                name = match.group(2)
                if color_str.startswith("#"):
                    color = color_str
        
        name = name.strip()
        
        if name not in self.swimlanes:
            # Create new swimlane
            swimlane_id = self.diagram.generate_id()
            
            # Calculate X for this swimlane
            swimlane_index = len(self.swimlanes)
            swimlane_x = 40 + swimlane_index * 300
            swimlane_y = 40
            width = 300
            height = 2000 # Placeholder height
            
            style = self.style_manager.get_node_style("class", color)
            
            swimlane_node = Node(swimlane_id, html.escape(name), "swimlane", swimlane_x, swimlane_y, width, height, style)
            self.diagram.add_node(swimlane_node)
            self.swimlanes[name] = swimlane_node
            
        self.parent_stack = ["1", self.swimlanes[name].id]
        
        # Reset x_pos to center of swimlane (relative)
        # Center of 300 is 150. Default node width 120.
        # Start X = (300 - 120) / 2 = 90
        self.x_pos = 90

    def parse_skinparam(self, line):
        # Basic parsing: skinparam key value
        parts = line.strip().split()
        if len(parts) >= 3:
            key = parts[1]
            value = " ".join(parts[2:])
            self.style_manager.update_skinparam(key, value)
