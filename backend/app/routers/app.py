"""
应用路由
"""
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.app import (
    AppAddRequest,
    AppUpdateRequest,
    AppQueryRequest,
    AppCodeUpdateRequest,
    AppVO
)
from app.services.app_service import AppService
from app.entities.app import App
from app.common.response import ResultUtils, BaseResponse, Page
from app.common.exception import BusinessException, ErrorCode, ThrowUtils
from app.constants import AppConstant
import json
import os


router = APIRouter()


@router.post("/add", response_model=BaseResponse[int])
async def add_app(
    app_add_request: AppAddRequest,
    db: Session = Depends(get_db)
):
    """创建应用"""
    import logging
    logging.info(f"收到创建应用请求: {app_add_request}")
    try:
        ThrowUtils.throw_if(not app_add_request, ErrorCode.PARAMS_ERROR)
        
        logging.info("开始创建应用...")
        app_id = AppService.add_app(
            db=db,
            app_add_request=app_add_request,
            user_id=0  # 不需要用户，使用固定值
        )
        logging.info(f"应用创建成功，ID: {app_id}")
        return ResultUtils.success(app_id)
    except Exception as e:
        import traceback
        logging.error(f"创建应用失败: {e}\n{traceback.format_exc()}")
        raise


@router.get("/get/vo", response_model=BaseResponse[AppVO])
async def get_app_vo_by_id(
    id: int = Query(..., alias="id"),
    db: Session = Depends(get_db)
):
    """根据 id 获取应用视图对象"""
    import logging
    logging.info(f"收到获取应用请求: id={id}")
    try:
        ThrowUtils.throw_if(id <= 0, ErrorCode.PARAMS_ERROR)
        logging.info(f"开始查询应用: id={id}")
        app = db.query(App).filter(App.id == id, App.is_delete == 0).first()
        logging.info(f"应用查询结果: {app is not None}")
        ThrowUtils.throw_if(not app, ErrorCode.NOT_FOUND)
        app_vo = AppService.get_app_vo(app, db)
        logging.info(f"应用获取成功: id={id}")
        return ResultUtils.success(app_vo)
    except Exception as e:
        import traceback
        logging.error(f"获取应用失败: id={id}, error={e}\n{traceback.format_exc()}")
        raise


@router.get("/chat/gen/code")
async def chat_to_gen_code(
    app_id: int = Query(..., alias="appId"),
    message: str = Query(...),
    db: Session = Depends(get_db)
):
    """AI 代码生成（流式响应 SSE）"""
    import logging
    
    # FastAPI 会自动解码 URL 参数，message 已经是解码后的字符串
    # 显示可读的消息内容（限制长度避免日志过长）
    message_preview = message[:200] + "..." if len(message) > 200 else message if message else ""
    logging.info(f"[代码生成] app_id={app_id}, message长度={len(message) if message else 0}")
    logging.info(f"[代码生成] 消息内容: {message_preview}")
    ThrowUtils.throw_if(app_id <= 0, ErrorCode.PARAMS_ERROR, "应用 id 错误")
    ThrowUtils.throw_if(not message, ErrorCode.PARAMS_ERROR, "提示词不能为空")
    
    async def generate():
        """生成器函数 - 多 Agent 协作"""
        try:
            async for chunk in AppService.generate_code_stream(app_id, message, db):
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
            # 发送完成事件，确保前端能正确结束
            yield "event: done\n"
            yield "data: {\"type\": \"complete\"}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/get/preview-path/{app_id}", response_model=BaseResponse[str])
async def get_preview_path(
    app_id: int,
    db: Session = Depends(get_db)
):
    """获取应用预览路径"""
    app = db.query(App).filter(App.id == app_id, App.is_delete == 0).first()
    ThrowUtils.throw_if(not app, ErrorCode.NOT_FOUND, "应用不存在")
    
    code_gen_type = app.code_gen_type or "multi_file"
    dir_name = f"{code_gen_type}_{app_id}"
    preview_path = f"/api/static/{dir_name}/index.html"
    
    return ResultUtils.success(preview_path)


@router.post("/update", response_model=BaseResponse[bool])
async def update_app(
    app_update_request: AppUpdateRequest,
    db: Session = Depends(get_db)
):
    """更新应用"""
    # TODO: 实现更新逻辑
    return ResultUtils.success(True)


@router.post("/update/code", response_model=BaseResponse[bool])
async def update_app_code(
    app_code_update_request: AppCodeUpdateRequest,
    id: int = Query(..., alias="id"),
    db: Session = Depends(get_db)
):
    """更新应用代码"""
    from app.core.file_manager import FileManager
    
    app = db.query(App).filter(App.id == id, App.is_delete == 0).first()
    ThrowUtils.throw_if(not app, ErrorCode.NOT_FOUND, "应用不存在")
    
    # 使用 FileManager 保存代码到文件
    fm = FileManager(app_id=id)
    fm.write_file("index.html", app_code_update_request.code_content)
    
    return ResultUtils.success(True)


@router.post("/my/list/page/vo", response_model=BaseResponse[Page[AppVO]])
async def list_my_app_vo_by_page(
    query_request: AppQueryRequest,
    db: Session = Depends(get_db)
):
    """分页查询应用列表（不再区分用户）"""
    page_data = AppService.list_app_vo_by_page(
        db=db,
        query_request=query_request,
        user_id=None,
        only_mine=False
    )
    return ResultUtils.success(page_data)


@router.post("/good/list/page/vo", response_model=BaseResponse[Page[AppVO]])
async def list_good_app_vo_by_page(
    query_request: AppQueryRequest,
    db: Session = Depends(get_db)
):
    """分页查询推荐应用列表"""
    page_data = AppService.list_good_app_vo_by_page(
        db=db,
        query_request=query_request
    )
    return ResultUtils.success(page_data)


