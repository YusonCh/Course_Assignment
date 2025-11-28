"""
聊天消息服务 - 负责聊天消息的业务逻辑（简化版，移除用户相关功能）
"""
from sqlalchemy.orm import Session
from app.entities.chat_message import ChatMessage
from app.schemas.chat_message import ChatMessageQueryRequest, ChatMessageVO
from app.common.exception import BusinessException, ErrorCode, ThrowUtils
from typing import Optional, List
from datetime import datetime


class ChatMessageService:
    """聊天消息服务类"""
    
    @staticmethod
    def create_message(
        db: Session,
        project_id: int,
        message: str,
        message_type: str
    ) -> int:
        """创建聊天消息"""
        ThrowUtils.throw_if(not message, ErrorCode.PARAMS_ERROR, "消息内容不能为空")
        ThrowUtils.throw_if(message_type not in ["user", "ai"], ErrorCode.PARAMS_ERROR, "消息类型错误")
        
        chat_message = ChatMessage(
            project_id=project_id,
            message=message,
            message_type=message_type
        )
        
        db.add(chat_message)
        db.commit()
        db.refresh(chat_message)
        
        return chat_message.id
    
    @staticmethod
    def get_message_vo(message: ChatMessage) -> Optional[ChatMessageVO]:
        """获取聊天消息视图对象"""
        if not message:
            return None
        
        return ChatMessageVO(
            id=message.id,
            project_id=message.project_id,
            message=message.message,
            message_type=message.message_type,
            created_at=message.created_at
        )
    
    @staticmethod
    def list_messages_by_project(
        db: Session,
        query_request: ChatMessageQueryRequest
    ) -> dict:
        """根据项目ID查询聊天消息列表"""
        from app.common.response import Page
        
        # 构建查询
        query = db.query(ChatMessage).filter(
            ChatMessage.project_id == query_request.project_id,
            ChatMessage.deleted_at.is_(None)
        ).order_by(ChatMessage.created_at.desc())
        
        # 获取总数
        total = query.count()
        
        # 分页
        offset = (query_request.current - 1) * query_request.page_size
        messages = query.offset(offset).limit(query_request.page_size).all()
        
        # 转换为 VO
        message_vo_list = [ChatMessageService.get_message_vo(msg) for msg in messages]
        message_vo_list = [vo for vo in message_vo_list if vo is not None]
        
        # 构建分页响应
        records = []
        for vo in message_vo_list:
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
    def delete_message(db: Session, message_id: int) -> bool:
        """删除聊天消息（软删除）"""
        message = db.query(ChatMessage).filter(
            ChatMessage.id == message_id,
            ChatMessage.deleted_at.is_(None)
        ).first()
        
        if not message:
            raise BusinessException(ErrorCode.NOT_FOUND, "消息不存在")
        
        message.deleted_at = datetime.now()
        db.commit()
        return True

