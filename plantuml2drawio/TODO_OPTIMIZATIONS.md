# PlantUML to Draw.io 转换器深度优化与开发路线图

本清单旨在构建一个工业级、高保真的 PlantUML 到 Draw.io 转换器。当前版本仅实现了基础功能，以下是针对解析精度、格式支持、布局算法及工程化的详细优化目标。

**更新日期**: 2025年11月28日 (第二轮更新)

---

## 📊 完成度概览

| 模块 | 完成度 | 状态 |
|------|--------|------|
| 核心解析引擎 | 75% | 🟢 大部分完成 |
| 文本格式与富文本 | 95% | 🟢 基本完成 |
| 流程图 (Activity) | 98% | 🟢 基本完成 |
| 类图 (Class) | 75% | 🟡 进行中 |
| 样式与外观 | 65% | 🟢 大部分完成 |
| 布局算法 | 10% | 🔴 待开发 |
| Draw.io 特性适配 | 0% | 🔴 待开发 |
| 工程化与质量保证 | 55% | 🟡 进行中 |

---

## 1. 核心解析引擎 (Core Parsing Engine)
- [ ] **AST (抽象语法树) 重构**:
    - 放弃正则表达式逐行匹配，实现基于 Tokenizer 和 Parser 的完整编译器前端。
    - 构建节点树结构 (e.g., `Diagram` -> `Element` -> `Statement`)，以支持无限层级的嵌套。
- [x] **字符编码与中文支持**:
    - [x] 确保全链路 UTF-8 支持，解决中文乱码问题。
    - [x] 自动检测中文字符宽度，优化节点自动宽度的计算逻辑（中文字符通常占2个英文字符宽）。
- [x] **转义字符处理**:
    - [x] 支持 `\n` 换行符在节点 Label 中的正确渲染。
    - [ ] 支持 `\"`, `\\` 等常见转义序列。
    - [x] 处理 Label 中的特殊符号（如 `<`, `>`, `&`）在 XML 中的转义 (`&lt;`, `&gt;`, `&amp;`)。
- [x] **注释系统**:
    - [x] 支持单行注释 `'`。
    - [x] 支持块注释 `/' ... '/`。
    - [x] 忽略行尾注释。
- [x] **预处理器 (Preprocessor)**:
    - [x] 支持 `!define`, `!include`, `!ifdef`, `!else`, `!endif`。
    - [ ] 支持变量替换 `%date%`, `%filename%` 等。
    - [ ] 支持 `!includeurl` (网络资源)。

## 2. 文本格式与富文本 (Text & Formatting)
- [x] **Creole 语法支持**:
    - [x] 解析 `**Bold**`, `//Italic//`, `__Underline__`, `--Strike--`。
    - [x] 解析标题 `== Title ==`。
    - [x] 解析列表 `* Bullet`, `# Number`。
- [x] **HTML 标签支持**:
    - [x] 支持 `<b>`, `<i>`, `<u>`, `<font color="red">`, `<size:14>` 等内嵌 HTML 标签，并转换为 Draw.io 的 HTML Label 格式。
- [x] **超链接**:
    - [x] 支持 `[[http://link Label]]` 语法，转换为 Draw.io 的 HTML 链接格式。

## 3. 流程图 (Activity Diagram Beta) 深度优化
- [x] **复杂控制流**:
    - [x] **If-Elseif-Else**: 完美支持多重分支结构，自动计算菱形排布。
    - [x] **Switch/Case**: 支持 `switch`, `case` 语法。
    - [x] **循环**: 支持 `while`, `endwhile`, `repeat`, `repeat while` (后测循环)。
- [x] **端口与连线锚点**:
    - [x] **关键修复**: 强制 `if` 的 `yes` 分支从菱形底部 (`exitX=0.5;exitY=1`) 出发，`no` 分支从右侧 (`exitX=1;exitY=0.5`) 出发。
    - [x] 自动判断连线进入节点的最佳锚点 (EntryX/EntryY)。
- [x] **并发与同步**:
    - [x] 支持 `fork`, `fork again`, `end fork`，生成标准的同步条 (黑色粗横线)。
    - [x] 支持 `split`, `split again`, `end split`。
- [x] **泳道 (Swimlanes)**:
    - [x] 支持 `|Swimlane Name|` 语法。
    - [x] 自动将后续节点归属到对应的 Draw.io 容器 (`SWIMLANE`) 中。
    - [x] 自动计算泳道宽度以容纳内部节点。
- [x] **特殊节点**:
    - [x] 支持 `start`, `stop`, `end`, `detach`。
    - [x] 支持 `kill` 节点。
    - [ ] 支持圆形加"X"的结束节点 (样式待完善)。
- [x] **注释与分组 (New)**:
    - [x] 支持 `note right`, `note left`, `note top`, `note bottom`。
    - [x] 支持 `partition`, `group` 分组框。

## 4. 类图 (Class Diagram) 深度优化
- [x] **成员解析增强**:
    - [x] 完美解析可见性图标 (`+`, `-`, `#`, `~`)。
    - [x] 解析修饰符 `{static}`, `{abstract}`，对应 Draw.io 的下划线和斜体样式。
    - [ ] 解析字段类型与名称的分离，支持 `field : type` 和 `type field` 两种写法 (部分支持)。
- [x] **高级关系**:
    - [ ] 支持关联类 (Association Class) `(ClassA, ClassB) .. ClassC`。
    - [x] 支持多重性标注 `"1" *-- "many"`。
    - [x] 支持关系上的 Label 方向 (`<`, `>`)。
- [x] **容器结构**:
    - [x] 支持 `package`, `namespace` 嵌套。
    - [ ] 支持 `together { ... }` 布局提示。
- [x] **泛型与高级类型**:
    - [x] 正确渲染 `List<String>` 等泛型语法，防止 `<>` 被误认为 HTML 标签。
    - [x] 支持 `enum`, `interface`, `abstract class` 的显式定义。
    - [x] 支持 `note` 对类或关系的注释。

## 5. 样式与外观 (Styling & Skinparam)
- [x] **Skinparam 解析** (基础支持):
    - [x] 解析全局 `skinparam` 配置（如 `backgroundColor`, `handwritten`, `shadowing`）。
    - [x] 将 PlantUML 颜色名称（如 `AliceBlue`）映射为 Hex 值。
- [x] **Stereotypes (构造型)**:
    - [x] 支持 `<<Stereotype>>` 语法。
    - [ ] 根据 Stereotype 自动应用自定义样式（如 `<<Service>>` 显示为特定颜色）。
- [ ] **自定义图形**:
    - 支持 `sprite` 图标定义。
    - 尝试将常见图标映射为 Draw.io 的内置图标集。
- [x] **连线样式**:
    - [x] 支持 `-[dashed]->`, `-[dotted]->`, `-[#red,bold]->` 等线型定义。
    - [x] 支持 `hidden` 连线 (`-[hidden]-`) 用于辅助布局。

## 6. 布局算法 (Layout Algorithm) ⚠️ 高优先级
- [ ] **分层布局 (Hierarchical Layout)**:
    - 引入 **Dagre** 或 **Sugiyama** 算法的 Python 实现。
    - 自动计算节点的 Rank (层级) 和 Order (顺序)。
    - 最小化连线交叉 (Edge Crossing Minimization)。
- [ ] **正交路由 (Orthogonal Routing)**:
    - 计算连线的 Waypoints (拐点)，避免连线穿过节点实体。
- [ ] **碰撞检测**:
    - 确保节点之间保留最小间距 (Padding)。

## 7. Draw.io 特性适配
- [ ] **元数据 (Metadata)**:
    - 将 PlantUML 中的非可视信息写入 Draw.io 对象的 `Data` 属性中。
- [ ] **图层 (Layers)**:
    - 如果 PlantUML 使用了 `layer` 关键字，映射到 Draw.io 的图层。
- [ ] **库支持**:
    - 允许用户选择使用的 Draw.io 图形库 (如 AWS, Azure 图标库)。

## 8. 工程化与质量保证
- [x] **单元测试** (基础):
    - [x] 建立基础测试用例库。
    - [ ] 验证生成的 XML 是否符合 Draw.io Schema。
- [x] **错误报告**:
    - [x] 解析失败时记录警告日志，不中断转换 (Graceful Degradation)。
    - [ ] 在 GUI 中显示解析错误的具体行号和原因。
- [x] **命令行接口 (CLI)**:
    - [x] 支持 `python converter.py input.puml -o output.drawio` 批量转换。

## 9. 补充待办 (Supplementary Backlog)
- [x] **错误处理与鲁棒性**:
    - [x] 遇到无法解析的行时，记录警告但不中断整个转换过程 (Graceful Degradation)。
    - [x] 提供详细的日志输出，方便调试。
- [x] **全局样式配置**:
    - [x] 支持 `defaultFontName`, `defaultFontSize`, `defaultFontColor` 等全局配置。
    - [x] 支持 `monochrome` (黑白) 模式。
- [ ] **工程化**:
    - 添加 CI/CD 流程 (GitHub Actions)。
    - 打包为独立可执行文件 (PyInstaller)。
    - 编写用户使用文档 (README.md 更新)。

---

## 🎯 关键缺失功能与优先级建议

### 高优先级 (影响核心功能)
1. ~~**中文字符宽度计算**~~ ✅ 已实现
2. **布局算法** - 复杂图的节点可能重叠
3. ~~**连线样式解析**~~ ✅ 已实现
4. ~~**行尾注释**~~ ✅ 已实现

### 中优先级 (增强功能完整性)
5. ~~**预处理器支持**~~ ✅ 已实现 `!define`, `!include`, `!ifdef`
6. ~~**超链接支持**~~ ✅ 已实现
7. ~~**颜色名称映射**~~ ✅ 已实现
8. ~~**泳道自动宽度**~~ ✅ 已实现

### 低优先级 (锦上添花)
9. ~~**列表语法**~~ ✅ 已实现 Creole 列表语法
10. **Sprite 图标** - 自定义图标支持
11. **Draw.io 图层** - 高级功能

---

## 📝 优化更新记录

### 第二轮更新 (2025年11月28日)
1. ✅ **预处理器支持** - `!define`, `!include`, `!ifdef`, `!else`, `!endif`, `%date%`, `%time%`
2. ✅ **Creole 列表语法** - 支持 `*` 无序列表和 `#` 有序列表（带编号）
3. ✅ **泳道自动宽度** - 根据内部节点自动计算泳道尺寸
4. ✅ **错误处理 (Graceful Degradation)** - 解析失败时记录警告，继续转换
5. ✅ **全局样式配置** - 支持 `defaultFontName`, `defaultFontSize`, `defaultFontColor`
6. ✅ **单色模式** - 支持 `skinparam monochrome true`
7. ✅ **更多 skinparam** - 支持各种背景色和边框色设置

### 第一轮更新 (2025年11月28日)
1. ✅ **中文字符宽度自动计算** - 使用 `unicodedata.east_asian_width` 检测全宽字符
2. ✅ **颜色名称映射** - 支持 140+ 种 PlantUML 颜色名称到十六进制转换
3. ✅ **行尾注释处理** - 正确移除行尾注释，保留字符串内容
4. ✅ **超链接支持** - 将 `[[url label]]` 转换为 HTML `<a>` 标签
5. ✅ **连线样式修饰符** - 解析 `-[dashed]->`, `-[#red,bold]->` 等语法
6. ✅ **Kill 节点** - 支持 `kill` 关键字生成终止节点
7. ✅ **节点自动宽度** - 根据标签内容自动计算活动节点宽度

### 测试覆盖
- 新增 21 个单元测试用例
- 覆盖 TextUtils、StyleManager、ClassParser、ActivityParser
- 测试内容包括：颜色转换、中文宽度、预处理器、列表语法、skinparam 等
