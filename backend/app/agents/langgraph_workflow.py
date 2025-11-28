"""
基于 LangGraph 的工作流实现 - 三个 Agent 架构
"""
from typing import Dict, Any, AsyncGenerator, TypedDict, List, Optional, TYPE_CHECKING
from dataclasses import dataclass, field
from enum import Enum
from langgraph.graph import StateGraph, START, END

# 类型定义（放在文件开头，避免循环导入）
class AgentStatus(str, Enum):
    """Agent 状态"""
    IDLE = "idle"
    WORKING = "working"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class AgentResult:
    """Agent 执行结果"""
    agent_name: str
    status: AgentStatus
    output: str
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "agent_name": self.agent_name,
            "status": self.status.value,
            "output": self.output,
            "metadata": self.metadata or {}
        }


@dataclass
class WorkflowContext:
    """工作流上下文 - 存储整个工作流的状态和数据"""
    
    # 用户输入
    user_message: str
    
    # 数据存储（Agent 之间共享）
    data: Dict[str, Any] = field(default_factory=dict)
    
    # Agent 执行历史
    history: list = field(default_factory=list)
    
    # 元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def set(self, key: str, value: Any) -> None:
        """设置数据"""
        self.data[key] = value
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取数据"""
        return self.data.get(key, default)
    
    def has(self, key: str) -> bool:
        """检查是否存在某个键"""
        return key in self.data
    
    def add_history(self, agent_name: str, result: Any) -> None:
        """添加执行历史"""
        self.history.append({
            "agent": agent_name,
            "result": result
        })
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "user_message": self.user_message,
            "data": self.data,
            "history": self.history,
            "metadata": self.metadata
        }


# 延迟导入 agents，避免循环导入
if TYPE_CHECKING:
    from app.agents.agents.project_planner import ProjectPlannerAgent
    from app.agents.agents.code_generator import CodeGeneratorAgent
    from app.agents.agents.code_evaluator import CodeEvaluatorAgent


class WorkflowState(TypedDict):
    """工作流状态"""
    user_message: str
    context: WorkflowContext
    agent_updates: List[Dict[str, Any]]  # 用于流式更新
    project_planner_output: str
    code_generator_output: str
    code_evaluator_output: str
    current_agent: str


def create_langgraph_workflow():
    """
    创建基于 LangGraph 的工作流
    
    工作流结构：
    ProjectPlanner -> CodeGenerator -> CodeEvaluator -> END
    """
    # 延迟导入，在函数内部导入，避免循环导入
    from app.agents.agents.project_planner import ProjectPlannerAgent
    from app.agents.agents.code_generator import CodeGeneratorAgent
    from app.agents.agents.code_evaluator import CodeEvaluatorAgent
    
    # 创建 Agent 实例
    project_planner = ProjectPlannerAgent()
    code_generator = CodeGeneratorAgent()
    code_evaluator = CodeEvaluatorAgent()
    
    # 创建工作流图
    workflow = StateGraph(WorkflowState)
    
    # 定义节点函数
    async def project_planner_node(state: WorkflowState) -> Dict[str, Any]:
        """项目规划节点"""
        context = state["context"]
        agent_updates = state.get("agent_updates", []).copy()
        
        # 发送开始工作状态
        agent_updates.append({
            "agent": project_planner.role,
            "agent_name": project_planner.name,
            "status": "working",
            "message": f"{project_planner.name} 正在工作..."
        })
        
        try:
            result = await project_planner.execute(context)
            context.set("project_planner", result.output)
            context.add_history(project_planner.name, result.to_dict())
            
            # 发送完成状态
            agent_updates.append({
                "agent": project_planner.role,
                "agent_name": project_planner.name,
                "status": result.status.value,
                "message": f"{project_planner.name} 完成",
                "output": result.output,
                "metadata": result.metadata
            })
            
            return {
                "project_planner_output": result.output,
                "current_agent": "project_planner",
                "agent_updates": agent_updates,
                "context": context
            }
        except Exception as e:
            agent_updates.append({
                "agent": project_planner.role,
                "agent_name": project_planner.name,
                "status": "failed",
                "message": f"{project_planner.name} 执行失败: {str(e)}"
            })
            return {
                "current_agent": "project_planner",
                "agent_updates": agent_updates,
                "context": context
            }
    
    async def code_generator_node(state: WorkflowState) -> Dict[str, Any]:
        """代码生成节点"""
        context = state["context"]
        agent_updates = state.get("agent_updates", []).copy()
        
        # 发送开始工作状态
        agent_updates.append({
            "agent": code_generator.role,
            "agent_name": code_generator.name,
            "status": "working",
            "message": f"{code_generator.name} 正在工作..."
        })
        
        try:
            result = await code_generator.execute(context)
            context.set("code_generator", result.output)
            context.add_history(code_generator.name, result.to_dict())
            
            agent_updates.append({
                "agent": code_generator.role,
                "agent_name": code_generator.name,
                "status": result.status.value,
                "message": f"{code_generator.name} 完成",
                "output": result.output,
                "metadata": result.metadata
            })
            
            return {
                "code_generator_output": result.output,
                "current_agent": "code_generator",
                "agent_updates": agent_updates,
                "context": context
            }
        except Exception as e:
            agent_updates.append({
                "agent": code_generator.role,
                "agent_name": code_generator.name,
                "status": "failed",
                "message": f"{code_generator.name} 执行失败: {str(e)}"
            })
            return {
                "current_agent": "code_generator",
                "agent_updates": agent_updates,
                "context": context
            }
    
    async def code_evaluator_node(state: WorkflowState) -> Dict[str, Any]:
        """代码评估节点"""
        context = state["context"]
        agent_updates = state.get("agent_updates", []).copy()
        
        # 发送开始工作状态
        agent_updates.append({
            "agent": code_evaluator.role,
            "agent_name": code_evaluator.name,
            "status": "working",
            "message": f"{code_evaluator.name} 正在工作..."
        })
        
        try:
            result = await code_evaluator.execute(context)
            context.set("code_evaluator", result.output)
            context.add_history(code_evaluator.name, result.to_dict())
            
            agent_updates.append({
                "agent": code_evaluator.role,
                "agent_name": code_evaluator.name,
                "status": result.status.value,
                "message": f"{code_evaluator.name} 完成",
                "output": result.output,
                "metadata": result.metadata
            })
            
            return {
                "code_evaluator_output": result.output,
                "current_agent": "code_evaluator",
                "agent_updates": agent_updates,
                "context": context
            }
        except Exception as e:
            agent_updates.append({
                "agent": code_evaluator.role,
                "agent_name": code_evaluator.name,
                "status": "failed",
                "message": f"{code_evaluator.name} 执行失败: {str(e)}"
            })
            return {
                "current_agent": "code_evaluator",
                "agent_updates": agent_updates,
                "context": context
            }
    
    # 添加节点
    workflow.add_node("project_planner", project_planner_node)
    workflow.add_node("code_generator", code_generator_node)
    workflow.add_node("code_evaluator", code_evaluator_node)
    
    # 设置边（连接节点）
    workflow.add_edge(START, "project_planner")
    workflow.add_edge("project_planner", "code_generator")
    workflow.add_edge("code_generator", "code_evaluator")
    workflow.add_edge("code_evaluator", END)
    
    # 编译工作流
    return workflow.compile()


class LangGraphWorkflow:
    """LangGraph 工作流包装类（兼容现有接口）"""
    
    def __init__(self):
        try:
            self.graph = create_langgraph_workflow()
        except Exception as e:
            print(f"LangGraph 工作流创建失败: {e}")
            raise
    
    async def execute_stream(
        self,
        context: WorkflowContext
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        流式执行工作流
        
        Args:
            context: 工作流上下文
            
        Yields:
            Agent 更新信息
        """
        # 初始化状态
        initial_state = {
            "user_message": context.user_message,
            "context": context,
            "agent_updates": [],
            "project_planner_output": "",
            "code_generator_output": "",
            "code_evaluator_output": "",
            "current_agent": ""
        }
        
        # 记录已发送的更新数量
        sent_count = 0
        
        # 流式执行工作流
        final_state = None
        async for state_update in self.graph.astream(initial_state):
            # state_update 是一个字典，键是节点名称，值是节点返回的状态更新
            for node_name, node_state in state_update.items():
                # 更新最终状态（累积所有更新）
                if isinstance(node_state, dict):
                    # 如果节点返回了 context，更新我们的 context 引用
                    if "context" in node_state:
                        updated_context = node_state["context"]
                        # 更新传入的 context 对象的数据（确保引用被正确更新）
                        context.data.clear()
                        context.data.update(updated_context.data)
                        context.history.clear()
                        context.history.extend(updated_context.history)
                        context.metadata.clear()
                        context.metadata.update(updated_context.metadata)
                        final_state = node_state
                    
                    # 检查是否有 agent_updates
                    if "agent_updates" in node_state:
                        agent_updates = node_state["agent_updates"]
                        # 只发送新增的更新
                        if len(agent_updates) > sent_count:
                            new_updates = agent_updates[sent_count:]
                            for update in new_updates:
                                yield update
                            sent_count = len(agent_updates)
        
        # 确保使用最终状态中的 context（再次更新以确保完整性）
        # 由于 LangGraph 的流式执行特性，最终状态可能已经在循环中更新，但为了保险再次更新
        if final_state and "context" in final_state:
            updated_context = final_state["context"]
            # 直接使用最终状态的 context，确保所有数据都被包含
            context.data.clear()
            context.data.update(updated_context.data)
            context.history.clear()
            context.history.extend(updated_context.history)
            context.metadata.clear()
            context.metadata.update(updated_context.metadata)
        
        # 最后发送上下文数据（确保 context 被包含在返回中）
        # 这样前端可以获取到完整的代码数据
        yield {
            "agent": "workflow",
            "agent_name": "工作流",
            "status": "completed",
            "message": "工作流执行完成",
            "context": context.to_dict()
        }
    
    async def execute(self, context: WorkflowContext) -> Dict[str, Any]:
        """
        同步执行工作流（收集所有结果）
        
        Args:
            context: 工作流上下文
            
        Returns:
            执行结果汇总
        """
        # 初始化状态
        initial_state = {
            "user_message": context.user_message,
            "context": context,
            "agent_updates": [],
            "project_planner_output": "",
            "code_generator_output": "",
            "code_evaluator_output": "",
            "current_agent": ""
        }
        
        # 执行工作流
        final_state = await self.graph.ainvoke(initial_state)
        
        # 收集结果
        results = {}
        if final_state.get("project_planner_output"):
            results["project_planner"] = {
                "status": "completed",
                "output": final_state["project_planner_output"]
            }
        if final_state.get("code_generator_output"):
            results["code_generator"] = {
                "status": "completed",
                "output": final_state["code_generator_output"]
            }
        if final_state.get("code_evaluator_output"):
            results["code_evaluator"] = {
                "status": "completed",
                "output": final_state["code_evaluator_output"]
            }
        
        return {
            "success": len(results) == 3,
            "results": results,
            "context": context.to_dict()
        }


# 全局工作流实例（单例模式）
_langgraph_workflow_instance: LangGraphWorkflow = None


def get_langgraph_workflow() -> LangGraphWorkflow:
    """获取 LangGraph 工作流实例（单例）"""
    global _langgraph_workflow_instance
    if _langgraph_workflow_instance is None:
        _langgraph_workflow_instance = LangGraphWorkflow()
    return _langgraph_workflow_instance


# ============================================================================
# 工作流工厂函数（向后兼容的别名）
# ============================================================================

def WebsiteGenerationWorkflow() -> LangGraphWorkflow:
    """网站生成工作流工厂函数（别名）"""
    return get_langgraph_workflow()


def create_website_generation_workflow() -> LangGraphWorkflow:
    """
    创建网站生成工作流（使用 LangGraph）
    
    工作流结构：
    ProjectPlanner -> CodeGenerator -> CodeEvaluator
    
    Returns:
        配置好的 LangGraph 工作流
    """
    return get_langgraph_workflow()


def get_website_generation_workflow() -> LangGraphWorkflow:
    """获取网站生成工作流实例（单例）- 使用 LangGraph"""
    return get_langgraph_workflow()
