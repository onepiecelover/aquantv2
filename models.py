"""
数据模型定义
"""
from datetime import datetime, date
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# === 枚举定义 ===

class TaskStatusEnum(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DataTypeEnum(str, Enum):
    """数据类型枚举"""
    STOCK_INFO = "stock_info"
    STOCK_MARKET = "stock_market"
    STOCK_CURRENT = "stock_current"


class ExchangeEnum(str, Enum):
    """交易所枚举"""
    SH = "SH"  # 上海证券交易所
    SZ = "SZ"  # 深圳证券交易所
    BJ = "BJ"  # 北京证券交易所


# === 股票相关模型 ===

class StockInfo(BaseModel):
    """股票基本信息模型"""
    stock_code: str = Field(..., description="股票代码", min_length=6, max_length=6)
    short_name: str = Field(..., description="股票简称")
    exchange: ExchangeEnum = Field(..., description="交易所")
    list_date: Optional[date] = Field(None, description="上市日期")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")
    
    class Config:
        json_encoders = {
            date: lambda v: v.isoformat() if v else None,
            datetime: lambda v: v.isoformat() if v else None
        }


class StockMarket(BaseModel):
    """股票行情数据模型"""
    stock_code: str = Field(..., description="股票代码", min_length=6, max_length=6)
    trade_date: date = Field(..., description="交易日期")
    open: Optional[float] = Field(None, description="开盘价")
    high: Optional[float] = Field(None, description="最高价")
    low: Optional[float] = Field(None, description="最低价")
    close: Optional[float] = Field(None, description="收盘价")
    volume: Optional[int] = Field(None, description="成交量(股)")
    amount: Optional[float] = Field(None, description="成交额(元)")
    change: Optional[float] = Field(None, description="涨跌额")
    change_pct: Optional[float] = Field(None, description="涨跌幅(%)")
    turnover_rate: Optional[float] = Field(None, description="换手率(%)")
    pre_close: Optional[float] = Field(None, description="昨收价")
    k_type: int = Field(1, description="K线类型：1.日；2.周；3.月")
    adjust_type: int = Field(1, description="复权类型：0.不复权；1.前复权；2.后复权")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    
    class Config:
        json_encoders = {
            date: lambda v: v.isoformat() if v else None,
            datetime: lambda v: v.isoformat() if v else None
        }


class StockCurrent(BaseModel):
    """股票实时行情模型"""
    stock_code: str = Field(..., description="股票代码", min_length=6, max_length=6)
    short_name: str = Field(..., description="股票简称")
    price: Optional[float] = Field(None, description="当前价格")
    change: Optional[float] = Field(None, description="涨跌额")
    change_pct: Optional[float] = Field(None, description="涨跌幅(%)")
    volume: Optional[int] = Field(None, description="成交量(股)")
    amount: Optional[float] = Field(None, description="成交额(元)")
    trade_time: datetime = Field(default_factory=datetime.now, description="行情时间")
    trade_date: date = Field(default_factory=lambda: datetime.now().date(), description="交易日期")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
            date: lambda v: v.isoformat() if v else None
        }


# === 请求和响应模型 ===

class DataCleaningRequest(BaseModel):
    """数据清洗请求模型"""
    data_type: DataTypeEnum = Field(..., description="数据类型")
    stock_codes: Optional[List[str]] = Field(None, description="指定股票代码列表，为空则处理所有股票")
    start_date: Optional[date] = Field(None, description="开始日期(仅用于行情数据)")
    end_date: Optional[date] = Field(None, description="结束日期(仅用于行情数据)")
    k_type: int = Field(1, description="K线类型：1.日；2.周；3.月")
    adjust_type: int = Field(1, description="复权类型：0.不复权；1.前复权；2.后复权")
    force_update: bool = Field(False, description="是否强制更新已存在的数据")
    
    class Config:
        json_encoders = {
            date: lambda v: v.isoformat() if v else None
        }


class DataCleaningResponse(BaseModel):
    """数据清洗响应模型"""
    task_id: str = Field(..., description="任务ID")
    status: TaskStatusEnum = Field(..., description="任务状态")
    message: str = Field(..., description="响应消息")
    data: Optional[Dict[str, Any]] = Field(None, description="响应数据")


class TaskStatusResponse(BaseModel):
    """任务状态响应模型"""
    task_id: str = Field(..., description="任务ID")
    status: TaskStatusEnum = Field(..., description="任务状态")
    progress: float = Field(0.0, description="进度百分比", ge=0.0, le=100.0)
    message: str = Field("", description="状态消息")
    total_count: int = Field(0, description="总数量")
    processed_count: int = Field(0, description="已处理数量")
    success_count: int = Field(0, description="成功数量")
    failed_count: int = Field(0, description="失败数量")
    start_time: Optional[datetime] = Field(None, description="开始时间")
    end_time: Optional[datetime] = Field(None, description="结束时间")
    error_details: Optional[List[str]] = Field(None, description="错误详情")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }


class StatsResponse(BaseModel):
    """统计信息响应模型"""
    total_stocks: int = Field(0, description="股票总数")
    by_exchange: Dict[str, int] = Field(default_factory=dict, description="按交易所统计")
    latest_update: Optional[datetime] = Field(None, description="最新更新时间")
    data_date_range: Optional[Dict[str, Any]] = Field(None, description="数据日期范围")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }


# === 任务管理模型 ===

class TaskInfo(BaseModel):
    """任务信息模型"""
    task_id: str = Field(..., description="任务ID")
    status: TaskStatusEnum = Field(TaskStatusEnum.PENDING, description="任务状态")
    progress: float = Field(0.0, description="进度百分比")
    message: str = Field("", description="状态消息")
    total_count: int = Field(0, description="总数量")
    processed_count: int = Field(0, description="已处理数量")
    success_count: int = Field(0, description="成功数量")
    failed_count: int = Field(0, description="失败数量")
    start_time: Optional[datetime] = Field(None, description="开始时间")
    end_time: Optional[datetime] = Field(None, description="结束时间")
    error_details: List[str] = Field(default_factory=list, description="错误详情")
    request_data: Optional[Dict[str, Any]] = Field(None, description="请求数据")
    
    def update_progress(self):
        """更新进度"""
        if self.total_count > 0:
            self.progress = (self.processed_count / self.total_count) * 100.0
        else:
            self.progress = 0.0
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }