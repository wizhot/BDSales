# 进销存管理系统 - 部署运行说明

## 系统架构
- **后端**: Python Flask
- **前端**: Bootstrap 5 + Jinja2 模板
- **数据库**: Firebird (sales.fdb)

## 文件结构
```
C:\Users\weber\Desktop\LH\sales\
├── sales.db              # 基本资料库 (商品/客户/单位/仓库)
├── sales_data.db         # 业务数据库 (销售单/明细)
└── web\
    ├── app.py            # Flask 主程序
    ├── db.py             # 数据库操作层
    ├── 启动服务.bat       # 前台启动
    ├── 后台启动.bat       # 后台启动
    └── templates\        # HTML模板
        ├── base.html
        ├── index.html
        └── ...
```

## 启动方法

### 方法1: 双击启动 (推荐)
```
双击运行: C:\Users\weber\Desktop\LH\sales\web\启动服务.bat
```
- 会打开命令行窗口显示日志
- 按 Ctrl+C 可停止服务
- 访问: http://127.0.0.1:5000

### 方法2: 后台启动
```
双击运行: C:\Users\weber\Desktop\LH\sales\web\后台启动.bat
```
- 无命令行窗口，后台运行
- 在任务管理器中结束 pythonw.exe 可停止

### 方法3: 命令行启动
```powershell
cd C:\Users\weber\Desktop\LH\sales\web
python app.py
```

### 方法4: PowerShell 后台运行
```powershell
Start-Process python -ArgumentList "C:\Users\weber\Desktop\LH\sales\web\app.py" -WindowStyle Hidden
```

## 访问地址
- 本机访问: http://127.0.0.1:5000
- 局域网访问: http://192.168.50.211:5000 (需确认本机IP)

## 功能模块
| 模块 | 路径 | 说明 |
|------|------|------|
| 仪表盘 | / | 统计数据概览 |
| 商品信息 | /products | 商品CRUD |
| 往来单位 | /partners | 客户+单位管理 |
| 仓库信息 | /warehouses | 仓库CRUD |
| 销售开单 | /sales/create | 新建销售单 |
| 经营历程 | /reports/history | 销售单管理 |
| 客户价格 | /customer_prices | 客户专属价格管理 |
| 查询报表 | /queries/* | 多种查询方式 |
| 销售排行 | /reports/ranking | 商品/客户排行 |
| 公司信息 | /company | 公司设置 |
| 系统初始化 | /system/init | 清空数据 |

## 常见问题

### Q: 页面无法访问
1. 检查服务是否启动 (任务管理器看 python/pythonw 进程)
2. 检查端口是否被占用: `netstat -ano | findstr :5000`
3. 检查防火墙设置

### Q: 数据显示乱码
- 数据库编码问题，已在导入时处理

## 开发调试
```powershell
cd C:\Users\weber\Desktop\LH\sales\web
python app.py
# debug=True 已开启，修改代码自动重载
```

## 技术支持
- 项目路径: C:\Users\weber\Desktop\LH\sales\web
- 日志: 命令行窗口实时输出
