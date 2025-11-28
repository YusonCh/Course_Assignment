"""
项目路由 - 重构后的项目相关 API（简化版，移除用户相关功能）
"""
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectUpdateRequest,
    ProjectQueryRequest,
    ProjectCodeUpdateRequest,
    ProjectVO
)
from app.services.project_service import ProjectService
from app.common.response import ResultUtils, BaseResponse, Page
from app.common.exception import BusinessException, ErrorCode, ThrowUtils
import json


router = APIRouter()


@router.post("/create", response_model=BaseResponse[int])
async def create_project(
    project_request: ProjectCreateRequest,
    db: Session = Depends(get_db)
):
    """创建项目"""
    ThrowUtils.throw_if(not project_request, ErrorCode.PARAMS_ERROR)
    
    project_id = ProjectService.create_project(
        db=db,
        project_request=project_request
    )
    return ResultUtils.success(project_id)


@router.get("/get", response_model=BaseResponse[ProjectVO])
async def get_project_by_id(
    id: int = Query(..., alias="id"),
    db: Session = Depends(get_db)
):
    """根据 id 获取项目"""
    ThrowUtils.throw_if(id <= 0, ErrorCode.PARAMS_ERROR)
    project = ProjectService.get_project_by_id(db, id)
    ThrowUtils.throw_if(not project, ErrorCode.NOT_FOUND, "项目不存在")
    project_vo = ProjectService.get_project_vo(project)
    return ResultUtils.success(project_vo)


@router.post("/list", response_model=BaseResponse[Page[ProjectVO]])
async def list_projects(
    query_request: ProjectQueryRequest,
    db: Session = Depends(get_db)
):
    """分页查询项目列表"""
    page_data = ProjectService.list_projects(
        db=db,
        query_request=query_request
    )
    return ResultUtils.success(page_data)


@router.post("/update", response_model=BaseResponse[bool])
async def update_project(
    project_update_request: ProjectUpdateRequest,
    id: int = Query(..., alias="id"),
    db: Session = Depends(get_db)
):
    """更新项目"""
    success = ProjectService.update_project(
        db=db,
        project_id=id,
        update_request=project_update_request
    )
    return ResultUtils.success(success)


@router.delete("/delete", response_model=BaseResponse[bool])
async def delete_project(
    id: int = Query(..., alias="id"),
    db: Session = Depends(get_db)
):
    """删除项目（软删除）"""
    ThrowUtils.throw_if(id <= 0, ErrorCode.PARAMS_ERROR)
    success = ProjectService.delete_project(db, id)
    return ResultUtils.success(success)


@router.get("/generate-code")
async def generate_code_stream(
    project_id: int = Query(..., alias="projectId"),
    message: str = Query(...),
    db: Session = Depends(get_db)
):
    """AI 代码生成（流式响应 SSE）"""
    ThrowUtils.throw_if(project_id <= 0, ErrorCode.PARAMS_ERROR, "项目 id 错误")
    ThrowUtils.throw_if(not message, ErrorCode.PARAMS_ERROR, "提示词不能为空")
    
    async def generate():
        """生成器函数 - 多 Agent 协作"""
        try:
            async for chunk in ProjectService.generate_code_stream(project_id, message, db):
                # chunk 已经是 JSON 字符串（Agent 更新）
                # 包装成 SSE 格式
                yield f"data: {chunk}\n\n"
            
            # 发送完成事件
            yield "event: done\n"
            yield "data: {\"type\": \"complete\"}\n\n"
        except Exception as e:
            import traceback
            traceback.print_exc()
            error_data = json.dumps({
                "type": "error",
                "message": str(e)
            }, ensure_ascii=False)
            yield f"data: {error_data}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/preview-path", response_model=BaseResponse[str])
async def get_preview_path(
    project_id: int = Query(..., alias="projectId"),
    db: Session = Depends(get_db)
):
    """获取项目预览路径"""
    project = ProjectService.get_project_by_id(db, project_id)
    ThrowUtils.throw_if(not project, ErrorCode.NOT_FOUND, "项目不存在")
    
    # 如果有保存的预览路径，返回它；否则生成默认路径
    if project.preview_path:
        preview_path = project.preview_path
    else:
        code_gen_type = project.code_gen_type or "multi_file"
        preview_path = f"/api/static/{code_gen_type}_{project_id}/index.html"
    
    return ResultUtils.success(preview_path)


@router.post("/update-code", response_model=BaseResponse[bool])
async def update_project_code(
    code_update_request: ProjectCodeUpdateRequest,
    id: int = Query(..., alias="id"),
    db: Session = Depends(get_db)
):
    """更新项目代码"""
    from app.core.file_manager import FileManager
    
    project = ProjectService.get_project_by_id(db, id)
    ThrowUtils.throw_if(not project, ErrorCode.NOT_FOUND, "项目不存在")
    
    # 使用 FileManager 保存代码到文件
    fm = FileManager(app_id=id)
    fm.write_file("index.html", code_update_request.code_content)
    
    return ResultUtils.success(True)

