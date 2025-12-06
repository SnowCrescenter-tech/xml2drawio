import html

class Node:
    def __init__(self, id, label, shape_type, x=0, y=0, width=120, height=60, style=None):
        self.id = id
        self.label = label
        self.shape_type = shape_type
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.style = style
        self.parent_id = "1" # Default parent is the root layer

class Edge:
    def __init__(self, id, source_id, target_id, label="", style=None, exit_point=None, entry_point=None):
        self.id = id
        self.source_id = source_id
        self.target_id = target_id
        self.label = label
        self.style = style
        self.exit_point = exit_point
        self.entry_point = entry_point

class Diagram:
    def __init__(self):
        self.nodes = []
        self.edges = []
        self.id_counter = 2
        self.width = 0
        self.height = 0

    def generate_id(self):
        self.id_counter += 1
        return str(self.id_counter)

    def add_node(self, node):
        self.nodes.append(node)

    def add_edge(self, edge):
        self.edges.append(edge)
