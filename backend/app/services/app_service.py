"""
应用服务
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.entities.app import App
from app.entities.chat_history import ChatHistory
from app.schemas.app import AppAddRequest, AppUpdateRequest, AppQueryRequest, AppVO
from app.common.exception import BusinessException, ErrorCode, ThrowUtils
from app.constants import CodeGenTypeEnum
from app.core.ai_service import AICodeGeneratorService
from app.core.parser import MultiFileCodeParser
from app.core.saver import MultiFileCodeSaver
from typing import Optional, List, AsyncGenerator


class AppService:
    """应用服务类"""
    
    @staticmethod
    def add_app(
        db: Session,
        app_add_request: AppAddRequest,
        user_id: int
    ) -> int:
        """创建应用"""
        ThrowUtils.throw_if(not app_add_request, ErrorCode.PARAMS_ERROR)
        
        # 创建应用
        app = App(
            app_name=app_add_request.app_name,
            cover=app_add_request.cover,
            init_prompt=app_add_request.init_prompt,
            code_gen_type=app_add_request.code_gen_type or CodeGenTypeEnum.MULTI_FILE,
            user_id=user_id,
            priority=0
        )
        
        db.add(app)
        db.commit()
        db.refresh(app)
        
        return app.id
    
    @staticmethod
    def get_app_vo(app: App, db: Session) -> AppVO:
        """获取应用视图对象"""
        if not app:
            return None
        
        app_vo = AppVO(
            id=app.id,
            appName=app.app_name,
            cover=app.cover,
            initPrompt=app.init_prompt,
            codeGenType=app.code_gen_type,
            priority=app.priority,
            userId=app.user_id,
            createTime=app.create_time,
            updateTime=app.update_time
        )
        
        # 不再关联用户信息（已简化）
        app_vo.user = None
        
        return app_vo
    
    @staticmethod
    def list_app_vo_by_page(
        db: Session,
        query_request: AppQueryRequest,
        user_id: Optional[int] = None,
        only_mine: bool = False
    ) -> dict:
        """分页查询应用列表"""
        from sqlalchemy import and_, or_
        from app.common.response import Page
        
        # 构建查询（不再按用户过滤）
        query = db.query(App).filter(App.is_delete == 0)
        
        # 应用名称模糊查询
        if query_request.app_name:
            query = query.filter(App.app_name.like(f"%{query_request.app_name}%"))
        
        # 用户ID过滤
        if query_request.user_id:
            query = query.filter(App.user_id == query_request.user_id)
        
        # 获取总数
        total = query.count()
        
        # 排序：优先级降序，创建时间降序
        query = query.order_by(App.priority.desc(), App.create_time.desc())
        
        # 分页
        offset = (query_request.current - 1) * query_request.page_size
        apps = query.offset(offset).limit(query_request.page_size).all()
        
        # 转换为 VO
        app_vo_list = [AppService.get_app_vo(app, db) for app in apps]
        
        # 构建分页响应 - Pydantic v2 使用 model_dump()
        records = []
        for vo in app_vo_list:
            if vo is None:
                continue
            if hasattr(vo, 'model_dump'):
                records.append(vo.model_dump(by_alias=True))
            elif hasattr(vo, 'dict'):
                records.append(vo.dict(by_alias=True))
            else:
                records.append(vo)
        
        page_data = {
            "records": records,
            "total": total,
            "current": query_request.current,
            "size": query_request.page_size
        }
        
        return page_data
    
    @staticmethod
    def list_good_app_vo_by_page(
        db: Session,
        query_request: AppQueryRequest
    ) -> dict:
        """分页查询推荐应用列表（按优先级排序）"""
        from sqlalchemy import and_
        from app.common.response import Page
        
        # 构建查询 - 只查询优先级大于0的应用
        query = db.query(App).filter(
            App.is_delete == 0,
            App.priority > 0
        )
        
        # 应用名称模糊查询
        if query_request.app_name:
            query = query.filter(App.app_name.like(f"%{query_request.app_name}%"))
        
        # 用户ID过滤
        if query_request.user_id:
            query = query.filter(App.user_id == query_request.user_id)
        
        # 获取总数
        total = query.count()
        
        # 排序：优先级降序，创建时间降序
        query = query.order_by(App.priority.desc(), App.create_time.desc())
        
        # 分页
        offset = (query_request.current - 1) * query_request.page_size
        apps = query.offset(offset).limit(query_request.page_size).all()
        
        # 转换为 VO
        app_vo_list = [AppService.get_app_vo(app, db) for app in apps]
        
        # 构建分页响应 - Pydantic v2 使用 model_dump()
        records = []
        for vo in app_vo_list:
            if vo is None:
                continue
            if hasattr(vo, 'model_dump'):
                records.append(vo.model_dump(by_alias=True))
            elif hasattr(vo, 'dict'):
                records.append(vo.dict(by_alias=True))
            else:
                records.append(vo)
        
        page_data = {
            "records": records,
            "total": total,
            "current": query_request.current,
            "size": query_request.page_size
        }
        
        return page_data
    
    @staticmethod
    async def generate_code_stream(
        app_id: int,
        user_message: str,
        db: Session
    ):
        """生成代码（流式）- 使用多 Agent 协作"""
        # 获取应用
        app = db.query(App).filter(App.id == app_id, App.is_delete == 0).first()
        if not app:
            raise BusinessException(ErrorCode.NOT_FOUND, "应用不存在")
        
        # 创建 AI 服务
        ai_service = AICodeGeneratorService()
        
        # 保存用户消息
        try:
            user_history = ChatHistory(
                app_id=app_id,
                user_id=app.user_id if app.user_id else 0,
                message=user_message,
                message_type="user"
            )
            db.add(user_history)
            db.commit()
        except Exception as e:
            import logging
            logging.error(f"保存用户消息失败: {e}")
            # 不中断流程
            pass
        
        # 收集代码片段用于最终保存
        code_parts = {
            "html": "",
            "css": "",
            "javascript": "",
            "json": "",
        }
        
        final_code_content = ""
        workflow_context_data = None
        currentStatus = {}
        
        # 流式生成代码（工作流模式）
        async for update_json in ai_service.generate_multi_file_code_stream(user_message):
            # 直接传递 Agent 更新（前端会解析）
            yield update_json
            
            # 解析更新以收集代码
            try:
                import json
                update = json.loads(update_json)
                
                # 如果是上下文数据（包含完整代码）
                if update.get("type") == "context":
                    workflow_context_data = update.get("data", {}).get("context", {})
                    if workflow_context_data:
                        # 优先使用 code_generator，兼容旧的 developer
                        context_data = workflow_context_data.get("data", {})
                        if "code_generator" in context_data:
                            final_code_content = context_data["code_generator"]
                        elif "developer" in context_data:
                            final_code_content = context_data["developer"]
                
                    # 如果是 Agent 更新
                elif update.get("type") == "agent_update":
                    data = update.get("data", {})
                    if data.get("message"):
                        currentStatus["message"] = data.get("message")
                    
                    # 收集代码生成器的输出（兼容旧的 developer）
                    agent_role = data.get("agent", "")
                    if (agent_role == "code_generator" or agent_role == "developer") and data.get("output"):
                        final_code_content = data["output"]
                    
                    # 如果是代码片段更新（如果有的话）
                    if data.get("code_type") and data.get("code"):
                        code_type = data["code_type"]
                        code = data["code"]
                        if code_type in code_parts:
                            code_parts[code_type] = code
            except Exception as e:
                print(f"解析更新失败: {e}")
                pass
        
        # 解析并保存代码
        try:
            # 添加调试日志
            import logging
            logging.info(f"准备解析代码: code_parts={code_parts}, final_code_content长度={len(final_code_content) if final_code_content else 0}, workflow_context_data存在={workflow_context_data is not None}")
            
            parsed_result = None
            
            # 优先使用收集到的代码片段
            if code_parts["html"] or code_parts["css"] or code_parts["javascript"]:
                logging.info(f"使用收集到的代码片段: html={len(code_parts['html'])}, css={len(code_parts['css'])}, js={len(code_parts['javascript'])}")
                parsed_result = MultiFileCodeResult(
                    html_code=code_parts["html"],
                    css_code=code_parts["css"],
                    js_code=code_parts["javascript"],
                    json_code=code_parts.get("json", "")
                )
            elif final_code_content:
                # 否则从完整输出中解析
                logging.info(f"从完整输出解析代码，长度={len(final_code_content)}")
                parsed_result = MultiFileCodeParser.parse(final_code_content)
                logging.info(f"解析结果: html_code长度={len(parsed_result.html_code)}, css_code长度={len(parsed_result.css_code)}, js_code长度={len(parsed_result.js_code)}")
            elif workflow_context_data:
                # 从工作流上下文获取
                context_data = workflow_context_data.get("data", {})
                # 优先使用 code_generator，兼容旧的 developer
                code_output = context_data.get("code_generator", "") or context_data.get("developer", "")
                if code_output:
                    logging.info(f"从工作流上下文解析代码，长度={len(code_output)}")
                    parsed_result = MultiFileCodeParser.parse(code_output)
                    logging.info(f"解析结果: html_code长度={len(parsed_result.html_code)}, css_code长度={len(parsed_result.css_code)}, js_code长度={len(parsed_result.js_code)}")
                else:
                    logging.error("工作流上下文中没有找到 code_generator 或 developer 输出")
                    raise ValueError("未能获取代码内容")
            else:
                logging.error("所有代码源都为空")
                raise ValueError("未能获取代码内容")
            
            # 最终检查解析结果
            if not parsed_result:
                raise ValueError("解析结果为空")
            
            if not parsed_result.html_code:
                logging.error(f"解析结果中没有 HTML 代码: {parsed_result}")
                raise ValueError("解析结果中 HTML 代码为空")
            
            # 保存代码
            logging.info(f"开始保存代码，app_id={app_id}")
            save_dir = MultiFileCodeSaver.save(parsed_result, app_id)
            logging.info(f"代码保存成功，目录={save_dir}")
            
            # 保存 AI 响应消息
            try:
                ai_message_content = "Code generation completed successfully."
                # 如果有最后的一条消息，尝试使用它
                if currentStatus.get("message"):
                   ai_message_content = currentStatus.get("message")
                
                ai_history = ChatHistory(
                    app_id=app_id,
                    user_id=app.user_id if app.user_id else 0,
                    message=ai_message_content,
                    message_type="ai"
                )
                db.add(ai_history)
                db.commit()
            except Exception as e:
                logging.error(f"保存AI消息失败: {e}")
                pass
                
        except Exception as e:
            # 如果解析或保存失败，记录错误但不中断流
            import logging
            logging.error(f"代码保存失败: {str(e)}")
            # 发送错误信息
            import json
            error_json = json.dumps({
                "type": "error",
                "message": f"代码保存失败: {str(e)}"
            }, ensure_ascii=False)
            yield error_json

