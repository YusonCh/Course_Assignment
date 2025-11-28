"""
项目服务 - 负责项目的业务逻辑（简化版，移除用户相关功能）
"""
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.entities.project import Project
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectUpdateRequest,
    ProjectQueryRequest,
    ProjectVO
)
from app.common.exception import BusinessException, ErrorCode, ThrowUtils
from app.constants import CodeGenTypeEnum
from app.core.saver import MultiFileCodeSaver
from app.core.parser import MultiFileCodeParser
from app.core.models import MultiFileCodeResult
from typing import Optional, AsyncGenerator
import json
import logging


class ProjectService:
    """项目服务类"""
    
    @staticmethod
    def create_project(
        db: Session,
        project_request: ProjectCreateRequest
    ) -> int:
        """创建项目"""
        ThrowUtils.throw_if(not project_request, ErrorCode.PARAMS_ERROR)
        
        # 创建项目
        project = Project(
            name=project_request.name,
            description=project_request.description,
            init_prompt=project_request.init_prompt,
            code_gen_type=project_request.code_gen_type or CodeGenTypeEnum.MULTI_FILE
        )
        
        db.add(project)
        db.commit()
        db.refresh(project)
        
        return project.id
    
    @staticmethod
    def get_project_vo(project: Project) -> Optional[ProjectVO]:
        """获取项目视图对象"""
        if not project:
            return None
        
        return ProjectVO(
            id=project.id,
            name=project.name,
            description=project.description,
            init_prompt=project.init_prompt,
            code_gen_type=project.code_gen_type,
            preview_path=project.preview_path,
            created_at=project.created_at,
            updated_at=project.updated_at
        )
    
    @staticmethod
    def get_project_by_id(db: Session, project_id: int) -> Optional[Project]:
        """根据 ID 获取项目"""
        return db.query(Project).filter(
            Project.id == project_id,
            Project.deleted_at.is_(None)
        ).first()
    
    @staticmethod
    def list_projects(
        db: Session,
        query_request: ProjectQueryRequest
    ) -> dict:
        """分页查询项目列表"""
        from app.common.response import Page
        
        # 构建查询
        query = db.query(Project).filter(Project.deleted_at.is_(None))
        
        # 项目名称模糊查询
        if query_request.name:
            query = query.filter(Project.name.like(f"%{query_request.name}%"))
        
        # 获取总数
        total = query.count()
        
        # 排序：创建时间降序
        query = query.order_by(Project.created_at.desc())
        
        # 分页
        offset = (query_request.current - 1) * query_request.page_size
        projects = query.offset(offset).limit(query_request.page_size).all()
        
        # 转换为 VO
        project_vo_list = [ProjectService.get_project_vo(project) for project in projects]
        project_vo_list = [vo for vo in project_vo_list if vo is not None]
        
        # 构建分页响应
        records = []
        for vo in project_vo_list:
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
    def update_project(
        db: Session,
        project_id: int,
        update_request: ProjectUpdateRequest
    ) -> bool:
        """更新项目"""
        project = ProjectService.get_project_by_id(db, project_id)
        ThrowUtils.throw_if(not project, ErrorCode.NOT_FOUND, "项目不存在")
        
        if update_request.name is not None:
            project.name = update_request.name
        if update_request.description is not None:
            project.description = update_request.description
        if update_request.init_prompt is not None:
            project.init_prompt = update_request.init_prompt
        
        db.commit()
        return True
    
    @staticmethod
    def delete_project(db: Session, project_id: int) -> bool:
        """删除项目（软删除）"""
        from datetime import datetime
        
        project = ProjectService.get_project_by_id(db, project_id)
        ThrowUtils.throw_if(not project, ErrorCode.NOT_FOUND, "项目不存在")
        
        project.deleted_at = datetime.now()
        db.commit()
        return True
    
    @staticmethod
    def update_preview_path(db: Session, project_id: int, preview_path: str) -> bool:
        """更新项目预览路径"""
        project = ProjectService.get_project_by_id(db, project_id)
        ThrowUtils.throw_if(not project, ErrorCode.NOT_FOUND, "项目不存在")
        
        project.preview_path = preview_path
        db.commit()
        return True
    
    @staticmethod
    async def generate_code_stream(
        project_id: int,
        user_message: str,
        db: Session
    ) -> AsyncGenerator[str, None]:
        """生成代码（流式）- 使用多 Agent 协作"""
        from app.core.ai_service import AICodeGeneratorService
        
        # 获取项目
        project = ProjectService.get_project_by_id(db, project_id)
        if not project:
            raise BusinessException(ErrorCode.NOT_FOUND, "项目不存在")
        
        # 创建 AI 服务
        ai_service = AICodeGeneratorService()
        
        # 收集代码片段用于最终保存
        code_parts = {
            "html": "",
            "css": "",
            "javascript": "",
            "json": "",
        }
        
        final_code_content = ""
        workflow_context_data = None
        
        # 流式生成代码（工作流模式）
        async for update_json in ai_service.generate_multi_file_code_stream(user_message):
            # 直接传递 Agent 更新（前端会解析）
            yield update_json
            
            # 解析更新以收集代码
            try:
                update = json.loads(update_json)
                
                # 如果是上下文数据（包含完整代码）
                if update.get("type") == "context":
                    workflow_context_data = update.get("data", {}).get("context", {})
                    if workflow_context_data:
                        context_data = workflow_context_data.get("data", {})
                        if "code_generator" in context_data:
                            final_code_content = context_data["code_generator"]
                        elif "developer" in context_data:
                            final_code_content = context_data["developer"]
                
                # 如果是 Agent 更新
                elif update.get("type") == "agent_update":
                    data = update.get("data", {})
                    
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
                logging.warning(f"解析更新失败: {e}")
                pass
        
        # 解析并保存代码
        try:
            # 额外检查：如果 workflow_context_data 存在但 final_code_content 为空，再次尝试提取
            if workflow_context_data and not final_code_content:
                context_data = workflow_context_data.get("data", {})
                logging.info(f"从 workflow_context_data 重新提取代码，可用keys: {list(context_data.keys())}")
                final_code_content = context_data.get("code_generator", "") or context_data.get("developer", "")
                if final_code_content:
                    logging.info(f"成功从 workflow_context_data 提取代码，长度={len(final_code_content)}")
            
            # 详细日志
            logging.info(f"=== 代码提取总结 ===")
            logging.info(f"project_id: {project_id}")
            logging.info(f"code_parts - html: {len(code_parts.get('html', ''))}, css: {len(code_parts.get('css', ''))}, js: {len(code_parts.get('javascript', ''))}")
            logging.info(f"final_code_content 长度: {len(final_code_content) if final_code_content else 0}")
            logging.info(f"workflow_context_data 存在: {workflow_context_data is not None}")
            if workflow_context_data:
                context_data = workflow_context_data.get("data", {})
                logging.info(f"workflow_context_data.keys: {list(context_data.keys())}")
                if "code_generator" in context_data:
                    logging.info(f"code_generator 输出长度: {len(context_data['code_generator'])}")
            
            logging.info(f"准备解析代码...")
            
            parsed_result = None
            
            # 优先使用收集到的代码片段
            if code_parts["html"] or code_parts["css"] or code_parts["javascript"]:
                logging.info(f"使用收集到的代码片段")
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
            elif workflow_context_data:
                # 从工作流上下文获取
                context_data = workflow_context_data.get("data", {})
                logging.info(f"工作流上下文数据: keys={list(context_data.keys())}")
                code_output = context_data.get("code_generator", "") or context_data.get("developer", "")
                if code_output:
                    logging.info(f"从工作流上下文解析代码，长度={len(code_output)}")
                    parsed_result = MultiFileCodeParser.parse(code_output)
                else:
                    logging.error(f"工作流上下文中没有找到 code_generator 或 developer 输出，可用keys: {list(context_data.keys())}")
                    raise ValueError("未能获取代码内容：工作流上下文中没有找到代码生成器的输出")
            else:
                logging.error("所有代码源都为空 - code_parts为空，final_code_content为空，workflow_context_data也为空")
                raise ValueError("未能获取代码内容：所有代码源都为空")
            
            # 最终检查解析结果
            if not parsed_result:
                logging.error(f"解析结果为 None")
                raise ValueError("代码解析结果为 None")
            
            if not parsed_result.html_code:
                logging.error(f"解析结果中没有 HTML 代码，html_code长度=0")
                raise ValueError("解析结果中 HTML 代码为空")
            
            logging.info(f"代码解析成功: html_code长度={len(parsed_result.html_code)}, css_code长度={len(parsed_result.css_code)}, js_code长度={len(parsed_result.js_code)}")
            
            # 保存代码
            logging.info(f"开始保存代码，project_id={project_id}")
            save_dir = MultiFileCodeSaver.save(parsed_result, project_id)
            logging.info(f"代码保存成功，目录={save_dir}")
            
            # 更新预览路径
            preview_path = f"/api/static/multi_file_{project_id}/index.html"
            ProjectService.update_preview_path(db, project_id, preview_path)
            logging.info(f"预览路径已更新: {preview_path}")
            
        except Exception as e:
            # 如果解析或保存失败，记录详细错误并发送给前端
            import traceback
            error_trace = traceback.format_exc()
            logging.error(f"代码保存失败: {str(e)}\n{error_trace}")
            error_json = json.dumps({
                "type": "error",
                "message": f"代码保存失败: {str(e)}"
            }, ensure_ascii=False)
            yield f"data: {error_json}\n\n"

