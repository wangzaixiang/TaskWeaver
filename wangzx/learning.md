# TaskWeaver 学习笔记

## 概述

TaskWeaver 是一个代码优先的AI智能体框架，专门用于数据分析任务的规划和执行。与传统聊天机器人不同，它保持对话历史和代码执行历史，支持复杂数据结构处理。

## 核心架构

### 三层架构设计
- **应用层** (`TaskWeaverApp`): 管理会话和依赖注入
- **会话层** (`Session`): 处理用户交互和状态管理  
- **角色层** (`Role`): 具体的AI代理执行任务

### 关键组件

#### 双角色协作模式
- **Planner** (`taskweaver/planner/planner.py`): 任务分解和规划，决定调用哪些插件
- **CodeInterpreter**: 代码生成和执行，处理数据分析任务

#### 内存系统 (`taskweaver/memory/`)
```
Session → Round → Post
```
- 保存对话历史和代码执行历史
- 维护变量状态和数据结构（如DataFrame）
- 支持经验学习和上下文压缩

#### 插件系统 (`taskweaver/plugin/`)
- YAML配置 + Python实现
- 封装领域特定算法和功能
- 通过函数调用方式被CodeInterpreter调用

## 工作流程

1. **用户输入** → Planner分析任务
2. **任务规划** → Planner制定执行计划
3. **代码生成** → CodeInterpreter生成Python代码
4. **代码执行** → 在隔离容器中执行（默认）
5. **状态保持** → 内存系统保存执行结果和变量
6. **迭代优化** → 根据结果调整后续步骤

## Planner 执行计划机制

### 双阶段规划设计

#### initial_plan vs plan 的区别
- **initial_plan**: 完整任务分解，标注依赖关系
- **plan**: 执行优化，合并可并行的步骤

#### 依赖关系类型
- **Sequential Dependency**: 顺序依赖，可一步执行
- **Interactive Dependency**: 交互依赖，需额外信息
- **No Dependency**: 无依赖，可并行执行

### Planner 提示词位置
**文件**: `taskweaver/planner/planner_prompt.yaml`

包含完整的角色定义、规划流程、响应格式和示例。

## 定义的 Worker 角色

### 核心执行角色
1. **CodeInterpreter**: 生成和执行Python代码
2. **CLIAgent**: 生成命令行界面命令
3. **PluginOrchestrator**: 仅通过插件函数编排任务

### 扩展功能角色
4. **WebSearch**: 网络搜索信息
5. **WebExplorer**: 网页浏览和交互
6. **DocumentRetriever**: 文档检索（RAG）
7. **ImageReader**: 图像内容分析
8. **Recepta**: 记录推理过程
9. **Echo**: 回显用户输入（测试用）

## 角色选择机制

### 决策流程
1. **配置驱动**: 在 `taskweaver_config.json` 中配置可用角色
2. **能力匹配**: Planner 获取所有 Worker 的功能描述
3. **LLM 决策**: 基于任务需求智能选择最适合的 Worker
4. **JSON 约束**: Schema 限制只能选择已配置的角色
5. **动态路由**: Session 根据 `send_to` 字段路由到对应实例

## 完整执行流程示例

### 任务：检测数据异常

#### 第1轮：任务规划
**User → Planner**: "请检测时间序列数据中的异常点"

**Planner 响应**:
```json
{
  "init_plan": "1. 获取数据并查看结构\n2. 确认列名 <交互式依赖于1>\n3. 执行异常检测 <顺序依赖于2>\n4. 报告结果 <交互式依赖于3>",
  "plan": "1. 获取数据并确认列名\n2. 执行异常检测\n3. 报告结果",
  "send_to": "CodeInterpreter",
  "message": "请从数据库获取时间序列数据并显示结构"
}
```

#### 第2轮：数据获取
**Planner → CodeInterpreter**: 获取数据请求
**CodeInterpreter → Planner**: 返回数据结构信息

#### 第3轮：参数确认  
**Planner → User**: 确认检测参数
**User → Planner**: 确认使用 ts 和 val 列

#### 第4轮：执行检测
**Planner → CodeInterpreter**: 调用 anomaly_detection 插件
**CodeInterpreter → Planner**: 返回检测结果

#### 第5轮：结果报告
**Planner → User**: 报告最终结果

## SharedMemory 机制

### 数据结构
```python
class SharedMemoryEntry:
    type: Literal["plan", "experience_sub_path", "example_sub_path"]
    content: str        # 共享内容
    scope: Literal["round", "conversation"]  # 有效范围
    id: str            # 唯一标识
```

### 存储内容类型
1. **Plan 信息**: Planner 将执行计划共享给 Workers
2. **Experience 路径**: 根据任务类型选择经验库
3. **Example 路径**: 为角色提供相关示例

### 使用示例
```python
# Planner 共享执行计划
SharedMemoryEntry.create(
    type="plan",
    scope="round",
    content="异常检测任务步骤：1.获取数据 2.检测异常 3.报告结果"
)
```

## 架构模式深度对比

### 1. TaskWeaver vs 传统 Multi-Agent

#### 基本架构差异

**TaskWeaver: 中心化协调模式**
```
User → Planner (中央协调器) → Workers (专门执行者)
       ↑                           ↓
       ←————————————————————————————
```

**传统 Multi-Agent: 分布式协作模式**  
```
Agent1 ←→ Agent2 ←→ Agent3
  ↕       ↕       ↕
Agent4 ←→ Agent5 ←→ Agent6
```

#### 详细对比表格

| 维度 | TaskWeaver | 传统 Multi-Agent | 优劣分析 |
|------|------------|------------------|----------|
| **协调方式** | 中央集权式 | 分布式协商 | TaskWeaver简化协调，Multi-Agent更灵活 |
| **角色定位** | Planner(协调) + Workers(执行) | 平等的智能体 | TaskWeaver职责明确，Multi-Agent自主性强 |
| **通信模式** | 星型拓扑 | 网状拓扑 | TaskWeaver通信简单，Multi-Agent交互丰富 |
| **状态管理** | 集中式内存 | 各Agent独立状态 | TaskWeaver状态一致，Multi-Agent状态分散 |
| **决策机制** | Planner统一决策 | 分布式共识 | TaskWeaver决策高效，Multi-Agent决策民主 |
| **错误处理** | 集中错误恢复 | 分布式错误处理 | TaskWeaver易调试，Multi-Agent容错性强 |

#### 实际应用场景对比

**TaskWeaver 擅长场景**:
- 数据分析工作流 (ETL → 分析 → 可视化)
- 有明确执行顺序的任务
- 需要状态保持的复杂计算

**传统 Multi-Agent 擅长场景**:
- 复杂分布式问题求解
- 需要多方协商的决策
- 高容错性要求的系统

### 2. TaskWeaver vs LLM Tool Call

#### 架构复杂度对比

**LLM Tool Call: 单层智能**
```python
# 简单的工具调用
def analyze_stock(symbol):
    data = get_stock_data(symbol)      # 工具调用1
    indicators = calculate_rsi(data)   # 工具调用2  
    chart = create_chart(data)         # 工具调用3
    return generate_report(indicators, chart)  # 工具调用4
```

**TaskWeaver: 多层智能**
```python
# 智能协调智能
Planner.plan("分析股票数据并生成报告")
# → 制定计划：1.获取数据 2.计算指标 3.生成图表 4.撰写报告

CodeInterpreter.execute("步骤1：获取股票数据")  
# → 智能选择数据源、处理API限制、数据清洗等

CodeInterpreter.execute("步骤2：计算技术指标")
# → 智能选择算法、参数优化、异常处理等
```

#### 详细对比表格

| 维度 | TaskWeaver | LLM Tool Call | 技术深度分析 |
|------|------------|---------------|------------|
| **智能层级** | 多层智能架构 | 单层智能调用 | TaskWeaver实现"智能调用智能" |
| **执行复杂度** | 支持复合任务 | 限于原子操作 | TaskWeaver可处理多步骤工作流 |
| **状态处理** | 跨轮次状态保持 | 无状态执行 | TaskWeaver支持数据流水线 |
| **错误恢复** | 智能分析修复 | 简单重试机制 | TaskWeaver具备错误诊断能力 |
| **代码生成** | 上下文感知生成 | 独立片段生成 | TaskWeaver理解前后依赖关系 |
| **工具编排** | 动态智能选择 | 静态预定义调用 | TaskWeaver根据情况调整策略 |

#### 性能和开发效率对比

**LLM Tool Call 优势**:
- 开发简单，学习成本低
- 执行速度快，无额外LLM开销
- 工具功能可预测，便于测试

**TaskWeaver 优势**:
- 处理复杂任务能力强
- 自适应错误处理
- 支持状态依赖的长流程

### 3. TaskWeaver vs Anthropic 多智能体系统

#### 系统设计哲学差异

**Anthropic: 动态研究团队模式**
```python
class AnthropicSystem:
    def research(self, query):
        # 动态创建研究团队
        lead_agent = LeadAgent()
        strategy = lead_agent.analyze_query(query)
        
        # 根据复杂度创建1-10+个子智能体
        subagents = []
        for aspect in strategy.research_aspects:
            agent = self.create_specialist_agent(aspect)
            subagents.append(agent)
        
        # 并行执行研究
        results = self.execute_parallel(subagents)
        return lead_agent.synthesize(results)
```

**TaskWeaver: 稳定项目团队模式**
```python
class TaskWeaverSystem:
    def __init__(self):
        # 预定义稳定团队
        self.planner = Planner()
        self.workers = {
            "CodeInterpreter": CodeInterpreter(),
            "WebSearch": WebSearch(),
            "DataAnalyst": DataAnalyst()
        }
    
    def execute_task(self, request):
        plan = self.planner.create_plan(request)
        for step in plan:
            worker = self.select_worker(step)
            result = worker.execute_with_context(step, self.memory)
            self.memory.update_state(result)
```

#### 详细技术对比

| 维度 | TaskWeaver | Anthropic 系统 | 深层差异分析 |
|------|------------|---------------|-------------|
| **智能体生命周期** | 持久化实例 | 临时动态创建 | TaskWeaver重用经验，Anthropic保持清洁状态 |
| **资源管理** | 固定资源分配 | 弹性资源调度 | TaskWeaver稳定可预测，Anthropic灵活适应 |
| **知识积累** | 跨会话学习 | 单次任务专精 | TaskWeaver构建经验库，Anthropic专注当前 |
| **任务分解** | 结构化流程 | 探索性发现 | TaskWeaver适合既定流程，Anthropic适合未知领域 |
| **并发能力** | 顺序执行为主 | 天然并行设计 | TaskWeaver保证依赖，Anthropic提高效率 |
| **成本控制** | 固定成本模型 | 动态成本优化 | TaskWeaver成本可预测，Anthropic按需付费 |

#### 具体应用场景深度分析

**复杂数据分析任务对比**:

**任务**: "分析某公司近5年财务数据，预测下年度营收并生成投资建议"

**TaskWeaver 执行方式**:
```
1. Planner 制定分析计划
2. CodeInterpreter 获取财务数据 (保持数据在内存)
3. CodeInterpreter 数据清洗和预处理 (复用数据)
4. CodeInterpreter 建立预测模型 (使用前期处理结果)
5. CodeInterpreter 生成可视化报告 (整合所有分析)
6. Planner 综合生成投资建议
```

**Anthropic 执行方式**:
```
1. Lead Agent 分析查询复杂度
2. 创建 Financial Data Agent (并行获取数据)
3. 创建 Market Analysis Agent (并行分析市场)
4. 创建 Prediction Model Agent (并行建立模型)
5. 创建 Risk Assessment Agent (并行评估风险)
6. Lead Agent 综合所有发现生成建议
```

**对比结果**:
- TaskWeaver: 数据处理连贯，状态保持好，适合深度分析
- Anthropic: 视角多元，信息全面，适合广度研究

#### 技术架构优劣势总结

**TaskWeaver 技术优势**:
- 状态持久化，支持复杂数据处理流水线
- 专业化 Worker，在特定领域经验丰富  
- 执行可控，便于调试和错误定位
- 成本固定，资源使用可预测

**TaskWeaver 技术劣势**:
- 扩展性有限，Worker 类型预定义
- 并行能力弱，主要依赖顺序执行
- 创新能力受限，基于既定模式思考

**Anthropic 技术优势**:
- 高度灵活，动态适应任务复杂度
- 并行效率高，多角度同时探索
- 探索能力强，擅长处理开放问题
- 90.2% 性能提升（相比单智能体）

**Anthropic 技术劣势**:
- 状态管理复杂，难以维护数据一致性
- 资源消耗不可预测，成本控制困难
- 调试复杂，分布式问题定位困难

## 设计哲学总结

**TaskWeaver**: "代码优先 + 中央协调"
- 通过代码执行保持状态
- Planner 作为"智慧大脑"统筹全局
- 适合数据分析工作流

**Anthropic 系统**: "动态研究 + 并行探索"  
- 动态创建专门研究智能体
- 并行探索多个研究方向
- 适合开放式研究任务

**传统 Multi-Agent**: "分布式智能 + 自主协作"
- 每个 Agent 具备完整智能
- 通过协商实现集体智慧
- 适合复杂分布式问题

## 核心特性

- **有状态执行**: 变量在多轮对话中持续存在
- **代码优先**: 通过生成Python代码处理复杂数据结构
- **容器隔离**: 代码在Docker容器中安全执行
- **插件扩展**: 通过插件封装领域特定功能
- **经验学习**: 从历史交互中学习优化

## 开发命令

```bash
# 安装依赖
pip install -r requirements.txt

# 运行测试
./scripts/run_pytest.sh

# 启动 TaskWeaver
python -m taskweaver -p ./project/

# 配置文件
project/taskweaver_config.json
```

TaskWeaver 代表了一种独特的多智能体架构设计，在数据分析领域提供了有状态、可控制、专业化的AI协作解决方案。