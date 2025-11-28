"""
代码评估智能体 - 通过自动化测试与分析，审核代码质量、功能及需求符合性
"""
from __future__ import annotations
from typing import TYPE_CHECKING
from openai import OpenAI
from app.config import settings
from app.agents.prompts import load_prompt

if TYPE_CHECKING:
    # 只在类型检查时导入，避免循环导入
    from app.agents.langgraph_workflow import WorkflowContext, AgentStatus, AgentResult


class CodeEvaluatorAgent:
    """代码评估智能体 - 审核代码质量、功能及需求符合性"""
    
    def __init__(self):
        self.name = "代码评估师"
        self.role = "code_evaluator"
        self.description = "通过自动化测试与分析，审核代码质量、功能及需求符合性"
        self.client = OpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
            timeout=120.0
        )
        self.model = settings.deepseek_model
        self.max_tokens = settings.deepseek_max_tokens
    
    def get_required_context_keys(self) -> list:
        """需要前置的项目规划和代码生成结果"""
        return ["project_planner", "code_generator"]
    
    def get_system_prompt(self) -> str:
        """获取系统提示词（从文件加载）"""
        return load_prompt("code_evaluator_prompt")
    
    async def execute(self, context: "WorkflowContext") -> "AgentResult":
        """执行代码评估任务"""
        # 运行时导入，避免循环导入
        from app.agents.langgraph_workflow import AgentStatus, AgentResult
        
        user_message = context.user_message
        # 从上下文获取前置的输出
        project_plan = context.get("project_planner", "")
        generated_code = context.get("code_generator", "")
        
        try:
            prompt = f"""项目规划：
{project_plan}

生成的代码：
{generated_code}

用户原始需求：
{user_message}

请对生成的代码进行全面评估，包括：
1. 代码质量评估
2. 功能完整性检查
3. 需求符合性验证
4. 测试建议

请输出详细的评估报告。"""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1500,
                temperature=0.5  # 降低温度，使评估更加客观
            )
            
            evaluation = response.choices[0].message.content
            
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.COMPLETED,
                output=evaluation,
                metadata={"type": "evaluation"}
            )
        except Exception as e:
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.FAILED,
                output=f"代码评估失败：{str(e)}"
            )
