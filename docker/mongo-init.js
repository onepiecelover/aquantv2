// MongoDB 初始化脚本
db = db.getSiblingDB('adata_stocks_v2');

// 创建集合
db.createCollection('stock_info');
db.createCollection('stock_market');
db.createCollection('stock_current');

// 创建索引
// 股票信息索引
db.stock_info.createIndex({ "stock_code": 1 }, { unique: true });
db.stock_info.createIndex({ "exchange": 1 });
db.stock_info.createIndex({ "list_date": 1 });
db.stock_info.createIndex({ "updated_at": 1 });

// 股票行情索引
db.stock_market.createIndex({ "stock_code": 1, "trade_date": 1, "k_type": 1, "adjust_type": 1 }, { unique: true });
db.stock_market.createIndex({ "trade_date": 1 });
db.stock_market.createIndex({ "stock_code": 1 });
db.stock_market.createIndex({ "created_at": 1 });

// 实时行情索引
db.stock_current.createIndex({ "stock_code": 1 }, { unique: true });
db.stock_current.createIndex({ "trade_time": 1 });

print('MongoDB 初始化完成');