"""
布局管理器 - 负责节点的智能布局和连线路由

实现分层布局算法 (Hierarchical Layout):
1. 分层: 将节点按照依赖关系分配到不同层级
2. 排序: 在每一层内对节点进行排序，最小化连线交叉
3. 定位: 计算每个节点的精确坐标
4. 路由: 计算连线的路径，避免穿过节点
"""

import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class LayoutManager:
    """分层布局管理器"""
    
    # 布局参数
    HORIZONTAL_SPACING = 60   # 节点水平间距
    VERTICAL_SPACING = 80     # 层级垂直间距
    SWIMLANE_PADDING = 50     # 泳道内边距
    SWIMLANE_HEADER = 30      # 泳道标题高度
    MIN_NODE_WIDTH = 80       # 最小节点宽度
    MIN_NODE_HEIGHT = 40      # 最小节点高度
    BRANCH_OFFSET = 180       # 分支水平偏移
    
    def __init__(self):
        self.layers = defaultdict(list)  # layer_index -> [node_ids]
        self.node_layer = {}             # node_id -> layer_index
        self.node_order = {}             # node_id -> order_in_layer
        self.positions = {}              # node_id -> (x, y)
        
    def layout(self, diagram):
        """
        对图进行布局
        分组处理：每个泳道内的节点单独布局
        """
        if not diagram.nodes:
            return
        
        # 获取节点映射
        node_map = {n.id: n for n in diagram.nodes}
        
        # 找出所有泳道和普通节点
        swimlanes = [n for n in diagram.nodes if n.shape_type == 'swimlane']
        
        if swimlanes:
            # 有泳道：对每个泳道内的节点分别布局
            self._layout_swimlanes(diagram, swimlanes, node_map)
        else:
            # 无泳道：优化布局但保留解析器的基础结构
            self._optimize_layout(diagram, node_map)
    
    def _optimize_layout(self, diagram, node_map):
        """
        优化布局：保留解析器的基础结构，但进行对齐优化
        """
        if not diagram.nodes:
            return
        
        # 识别特殊节点类型
        sync_nodes = [n for n in diagram.nodes if n.shape_type == 'sync']
        decision_nodes = [n for n in diagram.nodes if n.shape_type == 'decision']
        
        # 构建边映射
        outgoing = defaultdict(list)
        incoming = defaultdict(list)
        for edge in diagram.edges:
            outgoing[edge.source_id].append(edge.target_id)
            incoming[edge.target_id].append(edge.source_id)
        
        # 1. 优化 sync bar (fork/join) 的宽度和位置
        for sync in sync_nodes:
            children = outgoing.get(sync.id, [])
            parents = incoming.get(sync.id, [])
            
            if len(children) > 1:
                # 这是一个 fork bar - 宽度应该覆盖所有子节点
                child_nodes = [node_map.get(cid) for cid in children if cid in node_map]
                if child_nodes:
                    child_nodes = [n for n in child_nodes if n]
                    if child_nodes:
                        min_x = min(n.x for n in child_nodes)
                        max_x = max(n.x + n.width for n in child_nodes)
                        sync.width = max(100, max_x - min_x)
                        sync.x = min_x
                        
            elif len(parents) > 1:
                # 这是一个 join bar - 宽度应该覆盖所有父节点
                parent_nodes = [node_map.get(pid) for pid in parents if pid in node_map]
                if parent_nodes:
                    parent_nodes = [n for n in parent_nodes if n]
                    if parent_nodes:
                        min_x = min(n.x for n in parent_nodes)
                        max_x = max(n.x + n.width for n in parent_nodes)
                        sync.width = max(100, max_x - min_x)
                        sync.x = min_x
        
        # 2. 优化决策节点后的分支对齐
        for decision in decision_nodes:
            children = outgoing.get(decision.id, [])
            if len(children) >= 2:
                # 确保 "是" 分支在下方，"否" 分支在右侧
                child_nodes = [(cid, node_map.get(cid)) for cid in children if cid in node_map]
                child_nodes = [(cid, n) for cid, n in child_nodes if n]
                
                # 按 x 坐标排序，确保左边的在下方继续
                if len(child_nodes) >= 2:
                    child_nodes.sort(key=lambda x: x[1].x)
                    # 第一个子节点应该与决策节点居中对齐
                    first_child = child_nodes[0][1]
                    first_child.x = decision.x + (decision.width - first_child.width) / 2
        
        # 3. 优化整体居中（基于最宽层）
        self._center_align(diagram)
    
    def _center_align(self, diagram):
        """
        按 Y 坐标分层，然后进行水平居中对齐
        """
        if not diagram.nodes:
            return
        
        # 按 Y 坐标分组（允许一定误差）
        y_groups = defaultdict(list)
        for node in diagram.nodes:
            # 四舍五入到最近的 10 像素
            y_key = round(node.y / 10) * 10
            y_groups[y_key].append(node)
        
        # 找出最宽的层
        max_width = 0
        for y, nodes in y_groups.items():
            if len(nodes) == 1:
                layer_width = nodes[0].width
            else:
                min_x = min(n.x for n in nodes)
                max_x = max(n.x + n.width for n in nodes)
                layer_width = max_x - min_x
            max_width = max(max_width, layer_width)
        
        # 计算居中的起始 X（假设起点为 50）
        center_x = 50 + max_width / 2
        
        # 对每层进行居中
        for y, nodes in y_groups.items():
            if len(nodes) == 1:
                node = nodes[0]
                # 单节点居中
                node.x = int(center_x - node.width / 2)
            else:
                # 多节点：计算当前层宽度并居中整层
                nodes.sort(key=lambda n: n.x)
                current_min_x = nodes[0].x
                current_max_x = nodes[-1].x + nodes[-1].width
                current_width = current_max_x - current_min_x
                
                # 计算偏移量
                new_min_x = center_x - current_width / 2
                offset = new_min_x - current_min_x
                
                # 应用偏移
                for node in nodes:
                    node.x = int(node.x + offset)
        
    def _layout_swimlanes(self, diagram, swimlanes, node_map):
        """
        处理泳道布局
        """
        # 按泳道的 x 坐标排序（从左到右）
        swimlanes.sort(key=lambda s: s.x)
        
        current_x = 40  # 泳道起始 X
        
        for swimlane in swimlanes:
            # 找到该泳道内的所有子节点
            children = [n for n in diagram.nodes 
                       if n.parent_id == swimlane.id and n.shape_type != 'swimlane']
            
            if not children:
                # 空泳道，设置默认大小
                swimlane.x = current_x
                swimlane.width = 200
                swimlane.height = 300
                current_x += swimlane.width + 20
                continue
            
            # 按层级（Y坐标）对子节点分层
            self._layout_nodes_in_container(children, diagram)
            
            # 计算泳道大小（基于子节点）
            max_x = max(c.x + c.width for c in children)
            max_y = max(c.y + c.height for c in children)
            
            swimlane.x = current_x
            swimlane.y = 40
            swimlane.width = max(200, max_x + self.SWIMLANE_PADDING)
            swimlane.height = max(300, max_y + self.SWIMLANE_PADDING)
            
            current_x += swimlane.width + 20
    
    def _layout_nodes_in_container(self, nodes, diagram):
        """
        在容器（泳道/分组）内布局节点
        使用简单的从上到下、从左到右布局
        """
        if not nodes:
            return
        
        # 构建邻接图
        adjacency = defaultdict(list)
        reverse_adj = defaultdict(list)
        node_ids = {n.id for n in nodes}
        
        for edge in diagram.edges:
            if edge.source_id in node_ids and edge.target_id in node_ids:
                adjacency[edge.source_id].append(edge.target_id)
                reverse_adj[edge.target_id].append(edge.source_id)
        
        # 找到根节点（没有入边的节点）
        roots = [n for n in nodes if n.id not in reverse_adj]
        if not roots:
            roots = [nodes[0]]  # 如果有环，选第一个
        
        # BFS 分层
        layers = defaultdict(list)
        visited = set()
        queue = [(root, 0) for root in roots]
        node_layer_map = {}
        
        while queue:
            node, layer = queue.pop(0)
            if node.id in visited:
                continue
            visited.add(node.id)
            layers[layer].append(node)
            node_layer_map[node.id] = layer
            
            for child_id in adjacency.get(node.id, []):
                child_node = next((n for n in nodes if n.id == child_id), None)
                if child_node and child_node.id not in visited:
                    queue.append((child_node, layer + 1))
        
        # 处理未访问的节点（孤立节点）
        for node in nodes:
            if node.id not in visited:
                layers[0].append(node)
        
        # 计算每层的位置
        y = self.SWIMLANE_HEADER + self.SWIMLANE_PADDING
        
        for layer_idx in sorted(layers.keys()):
            layer_nodes = layers[layer_idx]
            x = self.SWIMLANE_PADDING
            max_height = 0
            
            for node in layer_nodes:
                node.x = x
                node.y = y
                x += node.width + self.HORIZONTAL_SPACING
                max_height = max(max_height, node.height)
            
            y += max_height + self.VERTICAL_SPACING
    
    def _layout_global(self, diagram, node_map):
        """
        全局布局（无泳道时使用）
        """
        # 构建邻接图
        adjacency = self._build_adjacency(diagram)
        reverse_adj = self._build_reverse_adjacency(diagram)
        
        # 分层
        self._assign_layers(diagram, adjacency, reverse_adj)
        
        # 层内排序
        self._order_nodes_in_layers(adjacency)
        
        # 计算位置
        self._calculate_positions(diagram)
        
        # 更新节点坐标
        self._apply_positions(diagram)
        
    def _build_adjacency(self, diagram):
        """构建邻接表"""
        adj = defaultdict(list)
        for edge in diagram.edges:
            adj[edge.source_id].append(edge.target_id)
        return adj
    
    def _build_reverse_adjacency(self, diagram):
        """构建反向邻接表"""
        rev_adj = defaultdict(list)
        for edge in diagram.edges:
            rev_adj[edge.target_id].append(edge.source_id)
        return rev_adj
    
    def _find_roots(self, diagram, reverse_adj):
        """找到根节点"""
        all_node_ids = {n.id for n in diagram.nodes}
        nodes_with_incoming = set(reverse_adj.keys())
        roots = all_node_ids - nodes_with_incoming
        
        if not roots and diagram.nodes:
            roots = {diagram.nodes[0].id}
            
        return list(roots)
    
    def _assign_layers(self, diagram, adjacency, reverse_adj):
        """使用最长路径算法分配层级"""
        self.layers.clear()
        self.node_layer.clear()
        
        roots = self._find_roots(diagram, reverse_adj)
        visited = set()
        queue = [(root, 0) for root in roots]
        
        while queue:
            node_id, layer = queue.pop(0)
            
            if node_id in visited:
                if layer > self.node_layer.get(node_id, -1):
                    self.node_layer[node_id] = layer
                continue
                
            visited.add(node_id)
            self.node_layer[node_id] = layer
            
            for child_id in adjacency.get(node_id, []):
                queue.append((child_id, layer + 1))
        
        for node in diagram.nodes:
            if node.id not in self.node_layer:
                self.node_layer[node.id] = 0
        
        for node_id, layer in self.node_layer.items():
            self.layers[layer].append(node_id)
    
    def _order_nodes_in_layers(self, adjacency):
        """层内排序"""
        max_layer = max(self.layers.keys()) if self.layers else 0
        
        for layer_idx in range(max_layer + 1):
            nodes_in_layer = self.layers[layer_idx]
            
            if layer_idx == 0:
                for i, node_id in enumerate(nodes_in_layer):
                    self.node_order[node_id] = i
            else:
                barycenters = []
                for node_id in nodes_in_layer:
                    parents = []
                    for parent_id, children in adjacency.items():
                        if node_id in children and self.node_layer.get(parent_id, -1) == layer_idx - 1:
                            parents.append(parent_id)
                    
                    if parents:
                        avg_pos = sum(self.node_order.get(p, 0) for p in parents) / len(parents)
                        barycenters.append((node_id, avg_pos))
                    else:
                        barycenters.append((node_id, len(barycenters)))
                
                barycenters.sort(key=lambda x: x[1])
                
                for i, (node_id, _) in enumerate(barycenters):
                    self.node_order[node_id] = i
    
    def _calculate_positions(self, diagram):
        """计算节点位置"""
        self.positions.clear()
        node_map = {n.id: n for n in diagram.nodes}
        
        layer_info = {}
        for layer_idx, node_ids in self.layers.items():
            total_width = 0
            max_height = 0
            for node_id in node_ids:
                node = node_map.get(node_id)
                if node:
                    total_width += node.width + self.HORIZONTAL_SPACING
                    max_height = max(max_height, node.height)
            layer_info[layer_idx] = {
                'total_width': total_width - self.HORIZONTAL_SPACING if total_width > 0 else 0,
                'max_height': max_height
            }
        
        y_offset = self.SWIMLANE_PADDING
        
        for layer_idx in sorted(self.layers.keys()):
            node_ids = self.layers[layer_idx]
            layer_height = layer_info[layer_idx]['max_height']
            
            sorted_nodes = sorted(node_ids, key=lambda nid: self.node_order.get(nid, 0))
            x_offset = self.SWIMLANE_PADDING
            
            for node_id in sorted_nodes:
                node = node_map.get(node_id)
                if node:
                    y_centered = y_offset + (layer_height - node.height) / 2
                    self.positions[node_id] = (x_offset, y_centered)
                    x_offset += node.width + self.HORIZONTAL_SPACING
            
            y_offset += layer_height + self.VERTICAL_SPACING
    
    def _apply_positions(self, diagram):
        """应用位置到节点"""
        for node in diagram.nodes:
            if node.id in self.positions:
                x, y = self.positions[node.id]
                node.x = int(x)
                node.y = int(y)


class EdgeRouter:
    """连线路由器"""
    
    def route_edges(self, diagram):
        """为所有边计算锚点"""
        node_map = {n.id: n for n in diagram.nodes}
        
        for edge in diagram.edges:
            source = node_map.get(edge.source_id)
            target = node_map.get(edge.target_id)
            
            if not source or not target:
                continue
            
            # 如果已经有锚点设置，跳过
            if edge.exit_point and edge.entry_point:
                continue
            
            exit_point, entry_point = self._calculate_anchor_points(source, target)
            
            if not edge.exit_point:
                edge.exit_point = exit_point
            if not edge.entry_point:
                edge.entry_point = entry_point
    
    def _calculate_anchor_points(self, source, target):
        """计算连线锚点"""
        # 计算绝对坐标（考虑父节点）
        src_x = source.x
        src_y = source.y
        tgt_x = target.x
        tgt_y = target.y
        
        src_cx = src_x + source.width / 2
        src_cy = src_y + source.height / 2
        tgt_cx = tgt_x + target.width / 2
        tgt_cy = tgt_y + target.height / 2
        
        dx = tgt_cx - src_cx
        dy = tgt_cy - src_cy
        
        if abs(dy) > abs(dx):
            if dy > 0:
                exit_point = {'x': 0.5, 'y': 1}
                entry_point = {'x': 0.5, 'y': 0}
            else:
                exit_point = {'x': 0.5, 'y': 0}
                entry_point = {'x': 0.5, 'y': 1}
        else:
            if dx > 0:
                exit_point = {'x': 1, 'y': 0.5}
                entry_point = {'x': 0, 'y': 0.5}
            else:
                exit_point = {'x': 0, 'y': 0.5}
                entry_point = {'x': 1, 'y': 0.5}
        
        return exit_point, entry_point


def apply_layout(diagram, layout_type='hierarchical'):
    """应用布局算法"""
    if layout_type == 'hierarchical':
        layout_manager = LayoutManager()
        layout_manager.layout(diagram)
    
    router = EdgeRouter()
    router.route_edges(diagram)
