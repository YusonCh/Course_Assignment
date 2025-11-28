"""
代码生成智能体 - 执行具体开发任务，依据指令利用编程工具实现代码解决方案
"""
from __future__ import annotations
from typing import TYPE_CHECKING
from openai import OpenAI
from app.config import settings
from app.agents.prompts import load_prompt

if TYPE_CHECKING:
    # 只在类型检查时导入，避免循环导入
    from app.agents.langgraph_workflow import WorkflowContext, AgentStatus, AgentResult


class CodeGeneratorAgent:
    """代码生成智能体 - 执行具体开发任务"""
    
    def __init__(self):
        self.name = "代码生成工程师"
        self.role = "code_generator"
        self.description = "执行具体开发任务，依据指令利用编程工具实现代码解决方案"
        self.client = OpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
            timeout=120.0
        )
        self.model = settings.deepseek_model
        self.max_tokens = settings.deepseek_max_tokens
    
    def get_required_context_keys(self) -> list:
        """需要前置的项目规划结果"""
        return ["project_planner"]
    
    def get_system_prompt(self) -> str:
        """获取系统提示词（从文件加载）"""
        return load_prompt("code_generator_prompt")
    
    async def execute(self, context: "WorkflowContext") -> "AgentResult":
        """执行代码生成任务"""
        # 运行时导入，避免循环导入
        from app.agents.langgraph_workflow import AgentStatus, AgentResult
        
        user_message = context.user_message
        # 从上下文获取前置的项目规划输出
        project_plan = context.get("project_planner", "")
        
        try:
            prompt = f"""项目规划：
{project_plan}

用户原始需求：
{user_message}

请根据以上项目规划，编写完整的网站代码（HTML、CSS、JavaScript）。确保代码完整、可运行，并严格按照规划中的技术规格和设计规范实现。"""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.max_tokens,
                temperature=0.7
            )
            
            code = response.choices[0].message.content
            
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.COMPLETED,
                output=code,
                metadata={"type": "code"}
            )
        except Exception as e:
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.FAILED,
                output=f"代码生成失败：{str(e)}"
            )
