"""
聊天消息路由 - 重构后的聊天相关 API（简化版，移除用户相关功能）
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.chat_message import ChatMessageQueryRequest, ChatMessageVO
from app.services.chat_message_service import ChatMessageService
from app.common.response import ResultUtils, BaseResponse, Page
from app.common.exception import BusinessException, ErrorCode, ThrowUtils


router = APIRouter()


@router.get("/messages", response_model=BaseResponse[Page[ChatMessageVO]])
async def list_chat_messages(
    project_id: int = Query(..., alias="projectId"),
    page_size: int = Query(10, alias="pageSize", ge=1, le=50),
    current: int = Query(1, ge=1),
    db: Session = Depends(get_db)
):
    """获取项目的聊天消息列表"""
    ThrowUtils.throw_if(project_id <= 0, ErrorCode.PARAMS_ERROR, "项目ID无效")
    
    query_request = ChatMessageQueryRequest(
        project_id=project_id,
        current=current,
        page_size=page_size
    )
    
    page_data = ChatMessageService.list_messages_by_project(
        db=db,
        query_request=query_request
    )
    
    return ResultUtils.success(page_data)


@router.post("/message", response_model=BaseResponse[int])
async def create_chat_message(
    project_id: int = Query(..., alias="projectId"),
    message: str = Query(...),
    message_type: str = Query(..., alias="messageType", regex="^(user|ai)$"),
    db: Session = Depends(get_db)
):
    """创建聊天消息"""
    ThrowUtils.throw_if(project_id <= 0, ErrorCode.PARAMS_ERROR, "项目ID无效")
    ThrowUtils.throw_if(not message, ErrorCode.PARAMS_ERROR, "消息内容不能为空")
    
    message_id = ChatMessageService.create_message(
        db=db,
        project_id=project_id,
        message=message,
        message_type=message_type
    )
    
    return ResultUtils.success(message_id)


@router.delete("/message", response_model=BaseResponse[bool])
async def delete_chat_message(
    id: int = Query(..., alias="id"),
    db: Session = Depends(get_db)
):
    """删除聊天消息（软删除）"""
    ThrowUtils.throw_if(id <= 0, ErrorCode.PARAMS_ERROR)
    success = ChatMessageService.delete_message(db, id)
    return ResultUtils.success(success)

