# 7103 Course Assignment

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 18+
- Poetry (Python 包管理)
- MySQL 数据库

### 后端设置

1. **安装依赖**
```bash
cd backend
poetry install
poetry shell
```

2. **配置环境变量**

在 `backend/` 目录下创建 `.env` 文件。你可以复制 `backend/.env.example` 作为模板：

```bash
cp backend/.env.example backend/.env
```

然后编辑 `backend/.env` 文件，配置以下变量：

#### 必需配置项

**数据库配置 (必需)**
```env
# MySQL 数据库连接字符串
# 格式: mysql+pymysql://用户名:密码@主机:端口/数据库名
DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/course_assignment
```

**AI 服务配置 - DeepSeek (必需)**
```env
# DeepSeek API Key (必需)
# 获取方式: https://platform.deepseek.com/api_keys
DEEPSEEK_API_KEY=sk-your_deepseek_api_key_here

# DeepSeek API 基础地址 (可选，默认值)
DEEPSEEK_BASE_URL=https://api.deepseek.com

# DeepSeek 模型名称 (可选，默认值)
DEEPSEEK_MODEL=deepseek-chat

# 最大 token 数 (可选，默认值)
DEEPSEEK_MAX_TOKENS=8192
```

#### 可选配置项

**服务器配置 (可选)**
```env
# 后端服务端口 (默认: 9000)
SERVER_PORT=9000

# API 上下文路径 (默认: /api)
SERVER_CONTEXT_PATH=/api
```

**Redis 配置 (可选，如果使用 Redis)**
```env
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=
```

**阿里云 DashScope 配置 (可选，备用 AI 服务)**
```env
# DashScope API Key (可选)
# 获取方式: https://dashscope.console.aliyun.com/apiKey
DASHSCOPE_API_KEY=your_dashscope_api_key_here
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
DASHSCOPE_MODEL=qwen-turbo
```

**Session 配置 (可选)**
```env
# Session 过期时间（秒，默认: 2592000 = 30天）
SESSION_EXPIRE_SECONDS=2592000
```

#### 环境变量说明

| 变量名 | 类型 | 必需 | 说明 |
|--------|------|------|------|
| `DATABASE_URL` | String | ✅ | MySQL 数据库连接字符串 |
| `DEEPSEEK_API_KEY` | String | ✅ | DeepSeek API 密钥，用于 AI 代码生成 |
| `DEEPSEEK_BASE_URL` | String | ❌ | DeepSeek API 地址（默认: https://api.deepseek.com） |
| `DEEPSEEK_MODEL` | String | ❌ | 使用的模型名称（默认: deepseek-chat） |
| `DEEPSEEK_MAX_TOKENS` | Integer | ❌ | 最大 token 数（默认: 8192） |
| `SERVER_PORT` | Integer | ❌ | 后端服务端口（默认: 9000） |
| `SERVER_CONTEXT_PATH` | String | ❌ | API 路径前缀（默认: /api） |
| `REDIS_HOST` | String | ❌ | Redis 主机地址（默认: localhost） |
| `REDIS_PORT` | Integer | ❌ | Redis 端口（默认: 6379） |
| `REDIS_DB` | Integer | ❌ | Redis 数据库编号（默认: 0） |
| `REDIS_PASSWORD` | String | ❌ | Redis 密码（默认: 无） |
| `DASHSCOPE_API_KEY` | String | ❌ | 阿里云 DashScope API 密钥（备用） |
| `SESSION_EXPIRE_SECONDS` | Integer | ❌ | Session 过期时间（默认: 2592000） |

#### 获取 API Key

- **DeepSeek API Key**: 
  1. 访问 https://platform.deepseek.com
  2. 注册/登录账号
  3. 进入 API Keys 页面
  4. 创建新的 API Key
  5. 复制并粘贴到 `.env` 文件中

- **DashScope API Key** (可选):
  1. 访问 https://dashscope.console.aliyun.com
  2. 注册/登录阿里云账号
  3. 进入 API Key 管理页面
  4. 创建新的 API Key

3. **初始化数据库**

创建 MySQL 数据库并执行 SQL 脚本：

```sql
-- 创建数据库
CREATE DATABASE course_assignment CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 使用数据库
USE course_assignment;

-- 执行 SQL 脚本（参考 sql/ 目录下的 SQL 文件）
SOURCE sql/create_data_mining_assignment.sql;
```

或者使用命令行：

```bash
mysql -u root -p < sql/create_data_mining_assignment.sql
```

4. **启动服务**
```bash
python run.py
```

后端服务将在 `http://localhost:9000` 启动

### 前端设置

```bash
cd frontend
npm install
npm run dev
```

前端开发服务器将在 `http://localhost:5173` 启动

## 项目结构

```
.
├── backend/          # 后端服务 (FastAPI)
│   ├── app/          # 应用主代码
│   ├── run.py        # 启动脚本
│   └── .env          # 环境变量配置（需要创建）
├── frontend/         # 前端应用 (Vue 3 + TypeScript)
├── tmp/              # 临时文件（生成的代码）
└── sql/              # 数据库脚本
```

## 注意事项

- ⚠️ **`.env` 文件包含敏感信息，不会提交到 Git**，请妥善保管
- ⚠️ **请确保数据库已正确配置并运行**，否则后端服务无法启动
- ⚠️ **AI API Key 是必需的**，没有有效的 API Key 无法使用代码生成功能
- ⚠️ **首次运行前必须执行数据库初始化脚本**，创建必要的表结构

## 故障排查

### 后端无法启动
- 检查 `.env` 文件是否存在且配置正确
- 检查数据库是否运行且连接字符串正确
- 检查端口 9000 是否被占用

### AI 代码生成失败
- 检查 `DEEPSEEK_API_KEY` 是否有效
- 检查网络连接是否正常
- 查看后端日志获取详细错误信息

### 数据库连接失败
- 检查 MySQL 服务是否运行
- 检查数据库用户名和密码是否正确
- 检查数据库是否已创建

## 开发说明

本项目是一个零代码应用生成器，使用 AI 自动生成网站代码。主要功能：

- 📝 通过自然语言描述生成完整的网站
- 🎨 支持多种网站类型（HTML、多文件网站等）
- 🔄 实时查看代码生成进度
- 📦 支持下载生成的代码
- 🔍 集成 arXiv API，可生成论文浏览网站

## License

本项目为课程作业项目。

