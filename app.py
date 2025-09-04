"""
FastAPI 应用和路由定义
"""
from datetime import datetime
from typing import Optional, List
from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from loguru import logger

from models import (
    DataCleaningRequest, DataCleaningResponse, TaskStatusResponse, 
    StatsResponse, TaskStatusEnum, DataTypeEnum
)
from services import data_cleaning_service
from database_factory import db_manager, DatabaseType
from config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    logger.info("启动数据清洗服务V2...")
    try:
        # 初始化数据库
        db_type = DatabaseType.MONGODB if settings.database_type.lower() == "mongodb" else DatabaseType.MYSQL
        await db_manager.initialize(db_type)
        logger.info("数据清洗服务V2启动成功")
        yield
    finally:
        # 关闭时清理
        logger.info("关闭数据清洗服务V2...")
        await db_manager.disconnect()
        logger.info("数据清洗服务V2已关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="基于 AData 的 A股股票数据清洗和持久化服务 V2 - 支持MongoDB和MySQL双数据库",
    lifespan=lifespan
)

# 添加 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理"""
    logger.error(f"未处理的异常: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "服务器内部错误", "detail": str(exc)}
    )


# === 健康检查接口 ===

@app.get("/")
async def root():
    """根路径"""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "database_type": settings.database_type
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    try:
        # 检查数据库连接
        try:
            # 测试数据库连接
            await db_manager.count_documents(settings.mongodb_collection_stocks)
            return {
                "status": "healthy",
                "timestamp": str(datetime.now()),
                "database": "connected",
                "database_type": settings.database_type
            }
        except Exception as e:
            return JSONResponse(
                status_code=503,
                content={
                    "status": "unhealthy",
                    "error": str(e),
                    "database_type": settings.database_type
                }
            )
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e)
            }
        )


# === 数据清洗接口 ===

@app.post("/api/v1/cleaning/start", response_model=DataCleaningResponse)
async def start_data_cleaning(request: DataCleaningRequest):
    """启动数据清洗任务"""
    try:
        logger.info(f"收到数据清洗请求: {request.dict()}")
        
        task_id = await data_cleaning_service.start_cleaning_task(request)
        
        return DataCleaningResponse(
            task_id=task_id,
            status=TaskStatusEnum.RUNNING,
            message="数据清洗任务已启动",
            data={"request": request.dict()}
        )
        
    except Exception as e:
        logger.error(f"启动数据清洗任务失败: {e}")
        raise HTTPException(status_code=500, detail=f"启动任务失败: {e}")


@app.get("/api/v1/cleaning/status/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    """获取任务状态"""
    try:
        task_info = await data_cleaning_service.get_task_status(task_id)
        
        if not task_info:
            raise HTTPException(status_code=404, detail="任务不存在")
        
        return TaskStatusResponse(
            task_id=task_info.task_id,
            status=task_info.status,
            progress=task_info.progress,
            message=task_info.message,
            total_count=task_info.total_count,
            processed_count=task_info.processed_count,
            success_count=task_info.success_count,
            failed_count=task_info.failed_count,
            start_time=task_info.start_time,
            end_time=task_info.end_time,
            error_details=task_info.error_details[-10:] if task_info.error_details else None  # 只返回最近10个错误
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取任务状态失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取任务状态失败: {e}")


@app.get("/api/v1/cleaning/tasks")
async def list_tasks(
    status: Optional[TaskStatusEnum] = Query(None, description="按状态过滤"),
    limit: int = Query(50, ge=1, le=100, description="限制返回数量")
):
    """获取任务列表"""
    try:
        tasks = []
        for task_id, task_info in data_cleaning_service.task_manager.tasks.items():
            # 状态过滤
            if status and task_info.status != status:
                continue
            
            tasks.append({
                "task_id": task_id,
                "status": task_info.status,
                "progress": task_info.progress,
                "message": task_info.message,
                "start_time": task_info.start_time,
                "end_time": task_info.end_time,
                "request_data": task_info.request_data
            })
        
        # 按开始时间倒序排序
        tasks.sort(key=lambda x: x.get('start_time') or datetime.min, reverse=True)
        
        # 限制返回数量
        tasks = tasks[:limit]
        
        return {"tasks": tasks, "total": len(tasks)}
        
    except Exception as e:
        logger.error(f"获取任务列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取任务列表失败: {e}")


@app.delete("/api/v1/cleaning/tasks/{task_id}")
async def cancel_task(task_id: str):
    """取消任务"""
    try:
        task_info = await data_cleaning_service.get_task_status(task_id)
        
        if not task_info:
            raise HTTPException(status_code=404, detail="任务不存在")
        
        if task_info.status in [TaskStatusEnum.COMPLETED, TaskStatusEnum.FAILED, TaskStatusEnum.CANCELLED]:
            return {"message": "任务已结束，无需取消"}
        
        # 更新任务状态为已取消
        data_cleaning_service.task_manager.update_task_status(
            task_id, TaskStatusEnum.CANCELLED, "任务已被用户取消"
        )
        
        return {"message": "任务已取消"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"取消任务失败: {e}")
        raise HTTPException(status_code=500, detail=f"取消任务失败: {e}")


# === 数据查询接口 ===

@app.get("/api/v1/stocks")
async def list_stocks(
    limit: int = Query(100, ge=1, le=1000, description="限制返回数量"),
    offset: int = Query(0, ge=0, description="偏移量"),
    exchange: Optional[str] = Query(None, description="交易所过滤(SH/SZ/BJ)"),
    keyword: Optional[str] = Query(None, description="按股票代码或简称搜索")
):
    """获取股票列表"""
    try:
        filter_dict = {}
        
        # 交易所过滤
        if exchange:
            filter_dict["exchange"] = exchange.upper()
        
        # 关键词搜索
        if keyword:
            # MongoDB支持正则表达式，MySQL需要特殊处理
            if settings.database_type.lower() == "mongodb":
                filter_dict["$or"] = [
                    {"stock_code": {"$regex": keyword, "$options": "i"}},
                    {"short_name": {"$regex": keyword, "$options": "i"}}
                ]
            else:
                # MySQL的简单LIKE搜索
                filter_dict["stock_code__like"] = f"%{keyword}%"
        
        # 获取总数
        total = await db_manager.count_documents(settings.mongodb_collection_stocks, filter_dict)
        
        # 获取数据
        stocks = await db_manager.find_many(
            settings.mongodb_collection_stocks,
            filter_dict,
            limit=limit,
            skip=offset,
            sort=[("stock_code", 1)]
        )
        
        return {
            "stocks": stocks,
            "total": total,
            "limit": limit,
            "offset": offset
        }
        
    except Exception as e:
        logger.error(f"获取股票列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取股票列表失败: {e}")


@app.get("/api/v1/stocks/{stock_code}")
async def get_stock_info(stock_code: str):
    """获取单个股票信息"""
    try:
        stock = await db_manager.find_one(
            settings.mongodb_collection_stocks,
            {"stock_code": stock_code}
        )
        
        if not stock:
            raise HTTPException(status_code=404, detail="股票不存在")
        
        return stock
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取股票信息失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取股票信息失败: {e}")


@app.get("/api/v1/stocks/{stock_code}/market")
async def get_stock_market(
    stock_code: str,
    start_date: Optional[str] = Query(None, description="开始日期(YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="结束日期(YYYY-MM-DD)"),
    k_type: int = Query(1, description="K线类型：1.日；2.周；3.月"),
    limit: int = Query(100, ge=1, le=1000, description="限制返回数量")
):
    """获取股票行情数据"""
    try:
        filter_dict = {"stock_code": stock_code, "k_type": k_type}
        
        # 日期过滤
        if start_date or end_date:
            date_filter = {}
            if start_date:
                date_filter["$gte"] = start_date
            if end_date:
                date_filter["$lte"] = end_date
            filter_dict["trade_date"] = date_filter
        
        # 获取数据
        market_data = await db_manager.find_many(
            settings.mongodb_collection_market,
            filter_dict,
            limit=limit,
            sort=[("trade_date", -1)]  # 按日期倒序
        )
        
        return {
            "stock_code": stock_code,
            "market_data": market_data,
            "count": len(market_data)
        }
        
    except Exception as e:
        logger.error(f"获取股票行情数据失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取股票行情数据失败: {e}")


@app.get("/api/v1/stats", response_model=StatsResponse)
async def get_stats():
    """获取统计信息"""
    try:
        # 股票总数
        total_stocks = await db_manager.count_documents(settings.mongodb_collection_stocks)
        
        # 按交易所统计
        by_exchange = {}
        for exchange in ["SH", "SZ", "BJ"]:
            count = await db_manager.count_documents(
                settings.mongodb_collection_stocks,
                {"exchange": exchange}
            )
            by_exchange[exchange] = count
        
        # 最新更新时间
        latest_stock = await db_manager.find_one(
            settings.mongodb_collection_stocks,
            {},
            sort=[("updated_at", -1)]
        )
        latest_update = latest_stock.get("updated_at") if latest_stock else None
        
        # 行情数据日期范围
        data_date_range = None
        try:
            # 使用聚合查询获取日期范围
            pipeline = [
                {"$group": {
                    "_id": None,
                    "min_date": {"$min": "$trade_date"},
                    "max_date": {"$max": "$trade_date"},
                    "count": {"$sum": 1}
                }}
            ]
            result = await db_manager.aggregate(settings.mongodb_collection_market, pipeline)
            if result:
                data_date_range = {
                    "start_date": result[0].get("min_date"),
                    "end_date": result[0].get("max_date"),
                    "total_records": result[0].get("count", 0)
                }
        except Exception as e:
            logger.warning(f"获取行情数据日期范围失败: {e}")
        
        return StatsResponse(
            total_stocks=total_stocks,
            by_exchange=by_exchange,
            latest_update=latest_update,
            data_date_range=data_date_range
        )
        
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {e}")


# === 快捷操作接口 ===

@app.post("/api/v1/quick/update-stocks")
async def quick_update_stocks():
    """快捷更新股票基本信息"""
    try:
        request = DataCleaningRequest(
            data_type=DataTypeEnum.STOCK_INFO,
            force_update=True
        )
        
        task_id = await data_cleaning_service.start_cleaning_task(request)
        
        return {
            "task_id": task_id,
            "message": "股票基本信息更新任务已启动"
        }
        
    except Exception as e:
        logger.error(f"启动股票信息更新失败: {e}")
        raise HTTPException(status_code=500, detail=f"启动更新失败: {e}")


@app.post("/api/v1/quick/update-market")
async def quick_update_market(
    stock_codes: Optional[List[str]] = None,
    days: int = Query(30, ge=1, le=365, description="更新最近N天的数据"),
    skip_existing: bool = Query(True, description="是否跳过已存在的数据")
):
    """快捷更新股票行情数据"""
    try:
        from datetime import timedelta
        
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days)
        
        request = DataCleaningRequest(
            data_type=DataTypeEnum.STOCK_MARKET,
            stock_codes=stock_codes,
            start_date=start_date,
            end_date=end_date,
            force_update=not skip_existing  # 如果跳过已存在，则不强制更新
        )
        
        task_id = await data_cleaning_service.start_cleaning_task(request)
        
        skip_msg = "，跳过已存在数据" if skip_existing else "，强制更新所有数据"
        
        return {
            "task_id": task_id,
            "message": f"股票行情数据更新任务已启动，更新最近{days}天的数据{skip_msg}"
        }
        
    except Exception as e:
        logger.error(f"启动行情数据更新失败: {e}")
        raise HTTPException(status_code=500, detail=f"启动更新失败: {e}")


@app.post("/api/v1/quick/incremental-update")
async def quick_incremental_update(
    stock_codes: Optional[List[str]] = None,
    days: int = Query(7, ge=1, le=30, description="增量更新最近N天的数据")
):
    """快捷增量更新股票行情数据（只增加新数据，不更新已有数据）"""
    try:
        from datetime import timedelta
        
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days)
        
        request = DataCleaningRequest(
            data_type=DataTypeEnum.STOCK_MARKET,
            stock_codes=stock_codes,
            start_date=start_date,
            end_date=end_date,
            force_update=False  # 不强制更新，跳过已存在数据
        )
        
        task_id = await data_cleaning_service.start_cleaning_task(request)
        
        return {
            "task_id": task_id,
            "message": f"股票行情数据增量更新任务已启动，增量更新最近{days}天的新数据（跳过已存在数据）"
        }
        
    except Exception as e:
        logger.error(f"启动增量更新失败: {e}")
        raise HTTPException(status_code=500, detail=f"启动增量更新失败: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )