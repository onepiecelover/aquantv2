-- MySQL 初始化脚本

-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS adata_stocks_v2 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE adata_stocks_v2;

-- 创建股票基本信息表
CREATE TABLE IF NOT EXISTS stock_info (
    stock_code VARCHAR(6) NOT NULL PRIMARY KEY COMMENT '股票代码',
    short_name VARCHAR(50) NOT NULL COMMENT '股票简称',
    exchange VARCHAR(2) NOT NULL COMMENT '交易所',
    list_date DATE NULL COMMENT '上市日期',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_exchange (exchange),
    INDEX idx_list_date (list_date),
    INDEX idx_updated_at (updated_at)
) COMMENT '股票基本信息表';

-- 创建股票行情表
CREATE TABLE IF NOT EXISTS stock_market (
    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    stock_code VARCHAR(6) NOT NULL COMMENT '股票代码',
    trade_date DATE NOT NULL COMMENT '交易日期',
    open_price DECIMAL(10,3) NULL COMMENT '开盘价',
    high_price DECIMAL(10,3) NULL COMMENT '最高价',
    low_price DECIMAL(10,3) NULL COMMENT '最低价',
    close_price DECIMAL(10,3) NULL COMMENT '收盘价',
    volume BIGINT NULL COMMENT '成交量(股)',
    amount DECIMAL(15,2) NULL COMMENT '成交额(元)',
    change_amount DECIMAL(10,3) NULL COMMENT '涨跌额',
    change_pct DECIMAL(8,3) NULL COMMENT '涨跌幅(%)',
    turnover_rate DECIMAL(8,3) NULL COMMENT '换手率(%)',
    pre_close DECIMAL(10,3) NULL COMMENT '昨收价',
    k_type INT NOT NULL DEFAULT 1 COMMENT 'K线类型：1.日；2.周；3.月',
    adjust_type INT NOT NULL DEFAULT 1 COMMENT '复权类型：0.不复权；1.前复权；2.后复权',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',    
    UNIQUE INDEX idx_stock_date_type (stock_code, trade_date, k_type, adjust_type),
    INDEX idx_trade_date (trade_date),
    INDEX idx_stock_code (stock_code),
    INDEX idx_created_at (created_at)
) COMMENT '股票行情表';

-- 创建实时行情表
CREATE TABLE IF NOT EXISTS stock_current (
    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    stock_code VARCHAR(6) NOT NULL COMMENT '股票代码',
    short_name VARCHAR(50) NOT NULL COMMENT '股票简称',
    price DECIMAL(10,3) NULL COMMENT '当前价格',
    change_amount DECIMAL(10,3) NULL COMMENT '涨跌额',
    change_pct DECIMAL(8,3) NULL COMMENT '涨跌幅(%)',
    volume BIGINT NULL COMMENT '成交量(股)',
    amount DECIMAL(15,2) NULL COMMENT '成交额(元)',
    trade_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '行情时间',
    trade_date DATE NOT NULL DEFAULT (DATE(CURRENT_TIMESTAMP)) COMMENT '交易日期',
    INDEX idx_stock_code (stock_code),
    INDEX idx_trade_time (trade_time),
    INDEX idx_trade_date (trade_date)
) COMMENT '股票实时行情表';

-- 创建用户（可选）
-- CREATE USER IF NOT EXISTS 'adata'@'%' IDENTIFIED BY 'adata123';
-- GRANT ALL PRIVILEGES ON adata_stocks_v2.* TO 'adata'@'%';
-- FLUSH PRIVILEGES;

-- 输出初始化完成信息
SELECT 'MySQL 数据库初始化完成' AS status;