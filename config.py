"""
配置管理模块
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """应用配置"""
    
    # 应用配置
    app_name: str = "AData Stock Cleaning Service V2"
    app_version: str = "2.0.0"
    debug: bool = False
    enable_tracemalloc: bool = True
    
    # 服务器配置
    host: str = "0.0.0.0"
    port: int = 8000
    
    # 数据库配置
    database_type: str = "mongodb"  # mongodb 或 mysql
    
    # MongoDB 配置
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_database: str = "adata_stocks_v2"
    mongodb_collection_stocks: str = "stock_info"
    mongodb_collection_market: str = "stock_market"
    
    # MySQL 配置
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = "password"
    mysql_database: str = "adata_stocks_v2"
    
    # 数据获取配置
    adata_proxy: bool = False
    adata_proxy_ip: Optional[str] = None
    adata_proxy_url: Optional[str] = None
    
    # 日志配置
    log_level: str = "INFO"
    log_file: str = "logs/app.log"
    
    # 数据清洗配置
    batch_size: int = 100
    retry_times: int = 3
    retry_delay: int = 1  # seconds
    
    # 多线程配置
    max_workers: int = 4  # 最大工作线程数
    thread_batch_size: int = 10  # 每个线程处理的股票数量
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# 全局配置实例
settings = Settings()