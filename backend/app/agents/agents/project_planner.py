"""
项目规划智能体 - 负责高层规划、软件架构设计，将需求拆解为含技术规格和依赖关系的可执行任务清单
"""
from __future__ import annotations
from typing import TYPE_CHECKING
from openai import OpenAI
from app.config import settings
from app.agents.prompts import load_prompt

if TYPE_CHECKING:
    # 只在类型检查时导入，避免循环导入
    from app.agents.langgraph_workflow import WorkflowContext, AgentStatus, AgentResult


class ProjectPlannerAgent:
    """项目规划智能体 - 负责高层规划、软件架构设计"""
    
    def __init__(self):
        self.name = "项目规划师"
        self.role = "project_planner"
        self.description = "负责高层规划、软件架构设计，将需求拆解为含技术规格和依赖关系的可执行任务清单"
        self.client = OpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
            timeout=120.0
        )
        self.model = settings.deepseek_model
        self.max_tokens = settings.deepseek_max_tokens
    
    def get_system_prompt(self) -> str:
        """获取系统提示词（从文件加载）"""
        return load_prompt("project_planner_prompt")
    
    async def execute(self, context: "WorkflowContext") -> "AgentResult":
        """执行项目规划任务"""
        # 运行时导入，避免循环导入
        from app.agents.langgraph_workflow import AgentStatus, AgentResult
        
        user_message = context.user_message
        
        try:
            prompt = f"""用户需求：
{user_message}

请进行项目规划，包括：
1. 需求分析和架构设计
2. 任务拆解（含技术规格和依赖关系）
3. UI/UX 设计规范
4. 技术实现要点

请输出详细的项目规划文档。"""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=2000,
                temperature=0.7
            )
            
            plan = response.choices[0].message.content
            
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.COMPLETED,
                output=plan,
                metadata={"type": "project_plan"}
            )
        except Exception as e:
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.FAILED,
                output=f"项目规划失败：{str(e)}"
            )
