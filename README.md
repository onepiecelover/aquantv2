# AData 股票数据清洗服务 V2

基于 AData 和 FastAPI 构建的新一代 A股股票数据清洗和持久化服务，支持 MongoDB 和 MySQL 双数据库，提供更强大的功能和更好的性能。

## ✨ 功能特性

### 🚀 核心功能

- **轻量级 Web 服务**: 基于 FastAPI 构建，性能优异，自动生成 API 文档
- **多线程处理**: 支持多线程并发处理股票数据，大幅提升处理速度
- **多数据源支持**: 集成 AData，支持多个数据源自动切换和容错
- **双数据库支持**: 同时支持 MongoDB 和 MySQL，通过适配器模式实现统一接口
- **异步任务处理**: 支持大量数据的异步批量处理，避免阻塞
- **智能跳过策略**: 支持跳过已存在数据，避免重复处理，提高效率
- **实时进度监控**: 提供任务进度实时查询接口，支持任务管理
- **命令行支持**: 提供完整的 CLI 工具，支持 Web 服务和命令行两种模式

### 📊 数据支持

#### 股票基本信息

- 股票代码、简称、交易所信息
- 上市日期、更新时间等
- 支持上海、深圳、北京三大交易所
- 数据来源：多个数据源自动切换

#### 股票行情数据

- 日K线、周K线、月K线数据
- 开高低收、成交量、成交额
- 涨跌幅、换手率等技术指标
- 支持前复权、后复权、不复权
- 支持历史数据批量获取和增量更新

#### 实时行情数据

- 当前价格、涨跌幅信息
- 实时成交量、成交额
- 支持批量获取多只股票实时行情

## 🛠️ 技术架构

### 架构设计

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI Web   │    │   CLI 命令行    │    │   定时任务      │
│     接口层      │    │     工具        │    │   调度器        │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
         ┌───────────────────────┴───────────────────────┐
         │              业务逻辑层 (Services)              │
         │    ┌─────────────┐  ┌─────────────┐           │
         │    │ 任务管理器   │  │ 数据清洗器   │           │
         │    └─────────────┘  └─────────────┘           │
         └───────────────────────┬───────────────────────┘
                                 │
         ┌───────────────────────┴───────────────────────┐
         │              数据适配层 (Adapters)             │
         │    ┌─────────────┐  ┌─────────────┐           │
         │    │  MongoDB    │  │    MySQL    │           │
         │    │   适配器    │  │   适配器    │           │
         │    └─────────────┘  └─────────────┘           │
         └───────────────────────┬───────────────────────┘
                                 │
         ┌───────────────────────┴───────────────────────┐
         │              数据源层 (AData)                  │
         │    ┌─────────────┐  ┌─────────────┐           │
         │    │   东方财富   │  │    新浪     │           │
         │    │     等      │  │    腾讯等    │           │
         │    └─────────────┘  └─────────────┘           │
         └─────────────────────────────────────────────────┘
```

### 技术栈

- **Web框架**: FastAPI 0.104.1
- **异步运行时**: uvicorn
- **数据库**: MongoDB (motor) / MySQL (aiomysql + SQLAlchemy)
- **数据处理**: pandas, numpy
- **数据验证**: pydantic
- **数据源**: AData 2.9.0
- **日志**: loguru
- **命令行**: click

## 📋 快速开始

### 环境要求

- Python 3.8+
- 数据库：MongoDB 4.0+ 或 MySQL 8.0+
- 网络连接（用于获取股票数据）

### 1. 克隆项目

```bash
git clone <repository-url>
cd aquantv2
```

### 2. 自动化安装（推荐）

```bash
# Linux/macOS
./start.sh setup

# Windows
start.bat setup
```

### 3. 手动安装

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
# Linux/macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件配置数据库连接
```

### 4. 配置数据库

#### MongoDB 配置

```bash
# .env 文件配置
DATABASE_TYPE=mongodb
MONGODB_URL=mongodb://localhost:27017
MONGODB_DATABASE=adata_stocks_v2
```

#### MySQL 配置

```bash
# .env 文件配置
DATABASE_TYPE=mysql
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=adata_stocks_v2
```

### 5. 启动服务

#### Web 服务模式

```bash
# 使用启动脚本
./start.sh serve

# 或直接使用 Python
python main.py serve --host 0.0.0.0 --port 8000
```

#### 命令行模式

```bash
# 检查服务状态
./start.sh status

# 清洗股票基本信息
./start.sh clean --data-type stock_info

# 清洗最近30天的行情数据
./start.sh clean --data-type stock_market --start-date 2024-01-01
```

## 🚀 性能优化

### 多线程处理

本服务支持多线程并发处理股票数据，显著提升数据获取和处理速度。

#### 性能对比

| 处理方式 | 线程数 | 100只股票耗时 | 加速比 |
|----------|-------|-------------|--------|
| 单线程   | 1     | ~300秒      | 1x     |
| 多线程   | 4     | ~80秒       | 3.75x  |
| 多线程   | 8     | ~45秒       | 6.7x   |

#### 配置建议

```bash
# 对于大量数据处理（推荐）
MAX_WORKERS=4
THREAD_BATCH_SIZE=10

# 对于小量数据或调试
MAX_WORKERS=1

# 对于高配置服务器
MAX_WORKERS=8
THREAD_BATCH_SIZE=20
```

#### 注意事项

- 线程数过多可能导致网络请求过于频繁，建议不超过8个
- 每个线程都会占用一定的内存，根据服务器配置调整
- 多线程会自动检测并跳过已存在的数据，提高效率

### 测试多线程性能

```bash
# 运行性能测试
python test_multithread.py
```

该测试脚本会对比单线程和多线程的处理性能，帮助您优化配置参数。

## 🔧 使用指南

### Web API 接口

服务启动后，访问以下地址：

- **API 文档**: <http://localhost:8000/docs>
- **健康检查**: <http://localhost:8000/health>
- **服务状态**: <http://localhost:8000/>

#### 主要 API 端点

##### 数据清洗接口

```bash
# 启动股票信息清洗任务
curl -X POST "http://localhost:8000/api/v1/cleaning/start" \
  -H "Content-Type: application/json" \
  -d '{
    "data_type": "stock_info",
    "force_update": true
  }'

# 启动行情数据清洗任务
curl -X POST "http://localhost:8000/api/v1/cleaning/start" \
  -H "Content-Type: application/json" \
  -d '{
    "data_type": "stock_market",
    "start_date": "2024-01-01",
    "end_date": "2024-12-31",
    "stock_codes": ["000001", "000002"],
    "k_type": 1,
    "adjust_type": 1
  }'

# 查询任务状态
curl "http://localhost:8000/api/v1/cleaning/status/{task_id}"

# 获取任务列表
curl "http://localhost:8000/api/v1/cleaning/tasks"
```

##### 数据查询接口

```bash
# 获取股票列表
curl "http://localhost:8000/api/v1/stocks?limit=100&exchange=SH"

# 获取单个股票信息
curl "http://localhost:8000/api/v1/stocks/000001"

# 获取股票行情数据
curl "http://localhost:8000/api/v1/stocks/000001/market?start_date=2024-01-01&limit=100"

# 获取统计信息
curl "http://localhost:8000/api/v1/stats"
```

##### 快捷操作接口

```bash
# 快速更新股票信息
curl -X POST "http://localhost:8000/api/v1/quick/update-stocks"

# 快速更新最近30天行情
curl -X POST "http://localhost:8000/api/v1/quick/update-market?days=30"
```

### 命令行工具

#### 基本命令

```bash
# 显示帮助
python main.py --help

# 启动 Web 服务
python main.py serve --host 0.0.0.0 --port 8000

# 检查服务状态
python main.py status

# 显示版本信息
python main.py version
```

#### 数据清洗命令

```bash
# 清洗股票基本信息
python main.py clean --data-type stock_info --force

# 清洗指定股票的行情数据（使用多线程）
python main.py clean \
  --data-type stock_market \
  --stock-codes "000001,000002,600000" \
  --start-date 2024-01-01 \
  --end-date 2024-12-31 \
  --k-type 1 \
  --adjust-type 1

# 跳过已存在数据（推荐）
python main.py clean \
  --data-type stock_market \
  --skip-existing

# 强制更新所有数据
python main.py clean \
  --data-type stock_market \
  --force

# 获取实时行情数据
python main.py clean --data-type stock_current
```

#### 数据管理命令

```bash
# 清理30天前的旧数据
python main.py cleanup --days 30 --confirm

# 清理指定集合的数据
python main.py cleanup --collection stock_market --days 60 --confirm
```

## ⚙️ 配置选项

### 环境变量配置

#### 应用配置

```bash
APP_NAME="AData Stock Cleaning Service V2"
APP_VERSION="2.0.0"
DEBUG=false
HOST=0.0.0.0
PORT=8000
```

#### 数据库配置

```bash
# 数据库类型选择
DATABASE_TYPE=mongodb  # mongodb 或 mysql

# MongoDB 配置
MONGODB_URL=mongodb://localhost:27017
MONGODB_DATABASE=adata_stocks_v2
MONGODB_COLLECTION_STOCKS=stock_info
MONGODB_COLLECTION_MARKET=stock_market

# MySQL 配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=password
MYSQL_DATABASE=adata_stocks_v2
```

#### 数据获取配置

```bash
# AData 代理设置
ADATA_PROXY=false
ADATA_PROXY_IP=
ADATA_PROXY_URL=

# 清洗配置
BATCH_SIZE=100
RETRY_TIMES=3
RETRY_DELAY=1

# 多线程配置
MAX_WORKERS=4         # 最大工作线程数，设置为1则使用单线程
THREAD_BATCH_SIZE=10  # 每个线程处理的股票批次大小
```

#### 日志配置

```bash
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
```

## 🐳 Docker 部署

### Docker Compose（推荐）

```yaml
version: '3.8'
services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_TYPE=mongodb
      - MONGODB_URL=mongodb://mongo:27017
    depends_on:
      - mongo
    
  mongo:
    image: mongo:7
    ports:
      - "27017:27017"
    volumes:
      - mongodb_data:/data/db

volumes:
  mongodb_data:
```

### 启动命令

```bash
docker-compose up -d
```

## 📊 数据模型

### 股票基本信息 (stock_info)

```json
{
  "stock_code": "000001",
  "short_name": "平安银行",
  "exchange": "SZ",
  "list_date": "1991-04-03",
  "created_at": "2024-01-01T10:00:00",
  "updated_at": "2024-01-01T10:00:00"
}
```

### 股票行情数据 (stock_market)

```json
{
  "stock_code": "000001",
  "trade_date": "2024-01-01",
  "open": 10.50,
  "high": 11.20,
  "low": 10.30,
  "close": 11.00,
  "volume": 12345678,
  "amount": 135802460.00,
  "change": 0.50,
  "change_pct": 4.76,
  "turnover_rate": 2.34,
  "pre_close": 10.50,
  "k_type": 1,
  "adjust_type": 1,
  "created_at": "2024-01-01T10:00:00"
}
```

### 实时行情数据 (stock_current)

```json
{
  "stock_code": "000001",
  "short_name": "平安银行",
  "price": 11.00,
  "change": 0.50,
  "change_pct": 4.76,
  "volume": 12345678,
  "amount": 135802460.00,
  "trade_time": "2024-01-01T15:00:00"
}
```

## 🔍 监控和调试

### 日志查看

```bash
# 查看实时日志
tail -f logs/app.log

# 查看错误日志
grep ERROR logs/app.log

# 按日期过滤日志
grep "2024-01-01" logs/app.log
```

### 性能监控

- 服务提供健康检查接口 `/health`
- 支持任务进度实时监控
- 详细的错误日志和调试信息

### 故障排除

#### 常见问题

1. **数据库连接失败**

   ```bash
   # 检查数据库状态
   python main.py status
   
   # 检查配置文件
   cat .env
   ```

2. **AData 数据获取失败**
   - 检查网络连接
   - 尝试设置代理
   - 检查 AData 版本

3. **内存不足**
   - 调整 `BATCH_SIZE` 参数
   - 增加系统内存
   - 分批处理数据

## 🤝 贡献指南

### 开发环境搭建

```bash
# 克隆代码
git clone <repository-url>
cd aquantv2

# 安装开发依赖
pip install -r requirements.txt
pip install pytest pytest-asyncio

# 运行测试
pytest
```

### 代码规范

- 遵循 PEP 8 代码风格
- 使用类型提示
- 编写完整的文档字符串
- 添加必要的单元测试

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🙏 致谢

- [AData](https://github.com/1nchaos/adata) - 提供优秀的A股数据接口
- [FastAPI](https://fastapi.tiangolo.com/) - 现代、快速的 Web 框架
- [Motor](https://motor.readthedocs.io/) - MongoDB 异步驱动
- [SQLAlchemy](https://www.sqlalchemy.org/) - Python SQL 工具包

## 📞 支持

如果您在使用过程中遇到问题，请：

1. 查看本文档的故障排除部分
2. 检查 [Issues](issues) 是否有类似问题
3. 提交新的 Issue 描述问题

---

**注意**: 本服务仅供学习和研究使用，请勿用于商业用途。股票投资有风险，请谨慎决策。
