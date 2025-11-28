"""
AI 代码生成服务 - 使用工作流模式
"""
import asyncio
from typing import AsyncGenerator, Dict, Any
from app.agents import get_website_generation_workflow
from app.agents.langgraph_workflow import WorkflowContext
from app.core.models import MultiFileCodeResult
from app.core.parser import MultiFileCodeParser
import json


class AICodeGeneratorService:
    """AI 代码生成服务 - 使用工作流模式"""
    
    def __init__(self):
        """初始化工作流"""
        self.workflow = get_website_generation_workflow()
    
    async def generate_multi_file_code_stream(
        self, 
        user_message: str
    ) -> AsyncGenerator[str, None]:
        """
        使用工作流生成多文件代码（流式）
        返回 SSE 格式的 Agent 工作状态和代码
        """
        # 创建工作流上下文
        context = WorkflowContext(user_message=user_message)
        
        # 创建心跳任务，定期发送心跳包保持连接
        import time
        last_update_time = time.time()
        heartbeat_interval = 30.0  # 30秒发送一次心跳
        
        def send_heartbeat():
            """发送心跳包"""
            return json.dumps({
                "type": "heartbeat",
                "data": {"message": "连接保持中..."}
            }, ensure_ascii=False)
        
        # 执行工作流，并获取更新后的 context
        # context 对象在工作流执行过程中会被更新（通过引用传递）
        has_sent_context = False
        async for agent_update in self.workflow.execute_stream(context):
            current_time = time.time()
            
            # 如果超过心跳间隔，先发送心跳包
            if current_time - last_update_time > heartbeat_interval:
                yield send_heartbeat()
                last_update_time = current_time
            
            # 检查是否是工作流完成消息（包含 context）
            if isinstance(agent_update, dict) and "context" in agent_update:
                # 这是工作流完成的消息，包含完整的 context
                # 发送 context 更新
                context_update = json.dumps({
                    "type": "context",
                    "data": {
                        "context": agent_update["context"]
                    }
                }, ensure_ascii=False)
                yield context_update
                has_sent_context = True
                # 同时发送 agent 更新
                agent_update_json = json.dumps({
                    "type": "agent_update",
                    "data": agent_update
                }, ensure_ascii=False)
                yield agent_update_json
            else:
                # 普通的 Agent 更新
                update_json = json.dumps({
                    "type": "agent_update",
                    "data": agent_update
                }, ensure_ascii=False)
                yield update_json
            
            last_update_time = current_time
        
        # 如果没有发送过 context，最后发送一次（确保 context 被发送）
        # 使用工作流执行后的 context（应该已经被更新）
        if not has_sent_context:
            final_update = json.dumps({
                "type": "context",
                "data": {
                    "context": context.to_dict()
                }
            }, ensure_ascii=False)
            yield final_update
    
    async def generate_multi_file_code(self, user_message: str) -> MultiFileCodeResult:
        """生成多文件代码（同步）"""
        # 创建工作流上下文
        context = WorkflowContext(user_message=user_message)
        
        # 执行工作流
        result = await self.workflow.execute(context)
        
        # 从上下文中获取代码（兼容旧的 developer）
        code_output = context.get("code_generator", "") or context.get("developer", "")
        
        if code_output:
            try:
                parsed = MultiFileCodeParser.parse(code_output)
                return parsed
            except Exception as e:
                print(f"代码解析失败: {e}")
        
        # 如果解析失败，返回空结果
        return MultiFileCodeResult(
            html_code="",
            css_code="",
            js_code=""
        )

