"""
静态文件路由 - 提供生成的网站文件
"""
from fastapi import APIRouter
from fastapi.responses import FileResponse
from fastapi import HTTPException
from pathlib import Path
from app.config import settings
import os

router = APIRouter()


@router.api_route("/static/{dir_name}/{file_path:path}", methods=["GET", "HEAD"])
async def serve_static_file(dir_name: str, file_path: str):
    """
    提供静态文件服务
    
    路径格式：/api/static/{dir_name}/{file_path}
    例如：/api/static/multi_file_1/index.html
    """
    # 构建文件路径
    base_dir = Path(settings.code_output_root_dir)
    full_path = base_dir / dir_name / file_path
    
    # 安全检查：确保路径在允许的目录内
    try:
        full_path = full_path.resolve()
        base_dir_resolved = base_dir.resolve()
        
        # 检查路径是否在基础目录内
        if not str(full_path).startswith(str(base_dir_resolved)):
            raise HTTPException(status_code=403, detail="访问被拒绝")
    except Exception:
        raise HTTPException(status_code=403, detail="无效的路径")
    
    # 检查文件是否存在
    if not full_path.exists() or not full_path.is_file():
        # 如果是 detail.html 不存在，返回 index.html（单页应用模式）
        # 这样可以让 JavaScript 根据 URL 参数显示详情页
        if file_path == "detail.html" or file_path.endswith("/detail.html"):
            index_path = base_dir / dir_name / "index.html"
            if index_path.exists() and index_path.is_file():
                return FileResponse(
                    path=str(index_path),
                    media_type="text/html"
                )
        raise HTTPException(status_code=404, detail="File does not exist")
    
    # 根据文件扩展名确定 MIME 类型
    media_type = None
    if file_path.endswith(".html"):
        media_type = "text/html"
    elif file_path.endswith(".css"):
        media_type = "text/css"
    elif file_path.endswith(".js"):
        media_type = "application/javascript"
    elif file_path.endswith(".json"):
        media_type = "application/json"
    
    # 返回文件
    return FileResponse(
        path=str(full_path),
        media_type=media_type
    )

