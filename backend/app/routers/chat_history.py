"""
聊天历史路由
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.entities.chat_history import ChatHistory
from app.common.response import ResultUtils, BaseResponse, Page
from app.common.exception import BusinessException, ErrorCode, ThrowUtils
from typing import List

router = APIRouter()


@router.get("/app/{app_id}", response_model=BaseResponse[Page[dict]])
async def list_app_chat_history(
    app_id: int,
    page_size: int = Query(10, alias="pageSize", ge=1, le=50),
    db: Session = Depends(get_db)
):
    """获取应用的聊天历史"""
    ThrowUtils.throw_if(app_id <= 0, ErrorCode.PARAMS_ERROR, "应用ID无效")
    
    # 查询聊天历史
    query = db.query(ChatHistory).filter(
        ChatHistory.app_id == app_id,
        ChatHistory.is_delete == 0
    ).order_by(ChatHistory.create_time.desc())
    
    # 获取总数
    total = query.count()
    
    # 分页查询
    chat_histories = query.limit(page_size).all()
    
    # 转换为字典列表
    records = []
    for chat in chat_histories:
        records.append({
            "id": chat.id,
            "message": chat.message,
            "messageType": chat.message_type,
            "appId": chat.app_id,
            "userId": chat.user_id,
            "createTime": chat.create_time.isoformat() if chat.create_time else None,
        })
    
    page_data = {
        "records": records,
        "total": total,
        "current": 1,
        "size": page_size
    }
    
    return ResultUtils.success(page_data)

