#!/usr/bin/env python3
"""
Lumoscribe AI - FastAPI主应用
基于Phase 1架构设计的微服务基础框架
"""

import os
import logging
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.utils import get_openapi
from starlette.middleware.base import BaseHTTPMiddleware
from core.config import settings
from core.logger import setup_logger
from core.database.connection import init_database, test_connection
from api.v1 import api_router
from core.exceptions import LumoscribeException

# 配置日志
setup_logger()
logger = logging.getLogger(__name__)

# 自定义中间件
class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件"""
    async def dispatch(self, request, call_next):
        import time
        start_time = time.time()
        
        # 记录请求信息
        logger.info(f"Request: {request.method} {request.url}")
        
        # 处理请求
        response = await call_next(request)
        
        # 记录响应信息
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(process_time)
        logger.info(f"Response: {response.status_code} - {process_time:.3f}s")
        
        return response

def create_app() -> FastAPI:
    """创建FastAPI应用实例"""
    app = FastAPI(
        title=settings.API_TITLE,
        description=settings.API_DESCRIPTION,
        version=settings.API_VERSION,
        debug=settings.DEBUG,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        openapi_url="/openapi.json" if settings.DEBUG else None,
    )
    
    # 配置CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )
    
    # 配置可信主机中间件
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"] if settings.DEBUG else settings.CORS_ORIGINS
    )
    
    # 添加自定义中间件
    app.add_middleware(RequestLoggingMiddleware)
    
    # 添加性能监控中间件
    from core.monitoring.middleware import PerformanceMonitoringMiddleware
    performance_middleware = PerformanceMonitoringMiddleware.start_background_tasks(app)
    app.add_middleware(PerformanceMonitoringMiddleware, enabled=True)
    
    # 注册路由
    app.include_router(api_router, prefix=f"/api/{settings.API_VERSION}")
    
    # 注意：健康检查功能已移至 api/v1/endpoints/health.py 中，避免重复定义
    
    # 根路径重定向到健康检查
    @app.get("/", include_in_schema=False)
    async def root():
        return {"message": "Lumoscribe AI API", "version": settings.API_VERSION}
    
    # 添加根路径的健康检查端点，用于测试
    @app.get("/health", include_in_schema=False)
    async def health_check():
        return {"status": "healthy"}
    
    # 全局异常处理器
    @app.exception_handler(LumoscribeException)
    async def lumoscribe_exception_handler(request: Request, exc: LumoscribeException):
        """处理Lumoscribe异常"""
        logger.error(f"LumoscribeException in {request.url}: {exc.message}", exc_info=True)
        return JSONResponse(
            status_code=exc.code,
            content=exc.to_dict()
        )
    
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """处理HTTP异常"""
        logger.warning(f"HTTPException in {request.url}: {exc.status_code} - {exc.detail}")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.detail,
                "code": exc.status_code,
                "timestamp": __import__('datetime').datetime.utcnow().isoformat(),
                "path": str(request.url)
            }
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """处理未捕获的异常"""
        logger.error(f"Unhandled exception in {request.url}: {str(exc)}", exc_info=True)
        from core.exceptions import LumoscribeException
        error = LumoscribeException(
            message="内部服务器错误",
            code=500,
            details={"original_error": str(exc)},
            operation="global_handler"
        )
        return JSONResponse(
            status_code=error.code,
            content=error.to_dict()
        )
    
    # 应用启动事件
    @app.on_event("startup")
    async def startup_event():
        """应用启动时的初始化"""
        logger.info("Starting Lumoscribe AI application...")
        
        # 初始化数据库
        try:
            init_database()
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
        
        # 测试数据库连接
        if not test_connection():
            logger.error("Database connection test failed")
            raise Exception("Database connection test failed")
        
        logger.info("Application startup completed successfully")
        logger.info("Performance monitoring system initialized")
    
    # 应用关闭事件
    @app.on_event("shutdown")
    async def shutdown_event():
        """应用关闭时的清理"""
        logger.info("Shutting down Lumoscribe AI application...")
        logger.info("Application shutdown completed")
    
    return app

# 创建应用实例
app = create_app()

# 自定义OpenAPI配置
def custom_openapi():
    """自定义OpenAPI配置"""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=settings.API_TITLE,
        version=settings.API_VERSION,
        description=settings.API_DESCRIPTION,
        routes=app.routes,
    )
    
    # 添加安全方案
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT"
        }
    }
    
    # 为所有端点添加安全要求
    for path in openapi_schema["paths"].values():
        for operation in path.values():
            if operation.get("operationId") != "health_check":
                operation["security"] = [{"BearerAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info" if not settings.DEBUG else "debug"
    )