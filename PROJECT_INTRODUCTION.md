# OpenManus-GUI 项目详细介绍

## 📖 一、项目概述

### 1.1 项目定位

OpenManus-GUI 是基于 OpenManus 项目的图形界面增强版本。OpenManus 是一个开源的通用 AI 智能体框架，灵感来源于 Manus 项目，但无需邀请码即可使用。本项目在原有命令行版本的基础上，添加了基于 Web 的 GUI 界面，使用户能够更直观地与 AI 智能体交互。

### 1.2 核心功能

- **智能任务执行**：接收用户自然语言指令，AI 自动规划并执行任务
- **实时进度监控**：通过 SSE（Server-Sent Events）实时推送任务执行状态
- **多模型支持**：支持 OpenAI、Anthropic Claude、Azure OpenAI、Ollama、Amazon Bedrock 等多种 LLM
- **工具调用能力**：AI 可以调用浏览器、搜索引擎等多种工具完成任务
- **可视化管理**：Web 界面管理任务、查看执行日志、下载结果

### 1.3 技术栈

| 类别 | 技术 |
|------|------|
| **Web 框架** | FastAPI + uvicorn |
| **前端模板** | Jinja2 + HTML/CSS/JS |
| **实时通信** | Server-Sent Events (SSE) |
| **LLM 调用** | OpenAI SDK (兼容多种 API) |
| **数据验证** | Pydantic |
| **日志系统** | Loguru |
| **Token 计数** | tiktoken |
| **浏览器自动化** | Playwright + browser-use |
| **配置管理** | TOML |

---

## 🏗️ 二、项目架构

### 2.1 目录结构

```
OpenManus-gui/
├── app/                          # 核心应用模块
│   ├── __init__.py               # 模块初始化
│   ├── config.py                 # 配置管理系统
│   ├── llm.py                    # LLM 调用封装
│   ├── schema.py                 # 数据结构定义
│   ├── logger.py                 # 日志系统
│   ├── exceptions.py             # 异常定义
│   └── bedrock.py                # Amazon Bedrock 适配层
│
├── app/agent/                    # 智能体模块（依赖原始 OpenManus）
│   └── manus.py                  # Manus 智能体
│
├── app/tool/                     # 工具模块（依赖原始 OpenManus）
│   └── browser_use_tool.py       # 浏览器自动化工具
│
├── config/                       # 配置文件目录
│   ├── config.toml               # 用户配置文件
│   ├── config.example.toml       # 配置示例
│   └── mcp.example.json          # MCP 配置示例
│
├── static/                       # 静态资源（前端）
├── templates/                    # HTML 模板
├── logs/                         # 日志文件目录
└── workspace/                    # 工作区目录
```

### 2.2 入口文件

项目提供多个入口文件，服务于不同场景：

| 文件 | 用途 | 说明 |
|------|------|------|
| `app.py` | **Web GUI 入口** | 启动 FastAPI Web 服务，提供图形界面 |
| `main.py` | **命令行入口** | 命令行模式运行 Manus 智能体 |
| `run_mcp.py` | MCP 工具模式 | 使用 MCP (Model Context Protocol) 协议的版本 |
| `run_flow.py` | 多智能体流程 | 支持多智能体协作的工作流版本 |
| `sandbox_main.py` | 沙箱模式 | 在 Docker 沙箱中运行智能体 |
| `run_mcp_server.py` | MCP 服务器 | 运行 MCP 协议服务器 |

---

## 🔄 三、核心数据流

### 3.1 Web GUI 任务执行流程

```mermaid
sequenceDiagram
    participant User as 用户浏览器
    participant Frontend as 前端页面
    participant API as FastAPI 后端
    participant TM as TaskManager
    participant Agent as Manus Agent
    participant LLM as LLM API
    participant Tools as 外部工具

    User->>Frontend: 1. 输入任务提示
    Frontend->>API: 2. POST /tasks {prompt}
    API->>TM: 3. create_task(prompt)
    TM-->>API: 4. 返回 task_id
    API-->>Frontend: 5. 返回 task_id
    
    Frontend->>API: 6. GET /tasks/{id}/events (SSE)
    API-->>Frontend: 7. 建立 SSE 连接
    
    API->>Agent: 8. run_task 异步执行
    Agent->>LLM: 9. 发送请求
    LLM-->>Agent: 10. 返回响应
    
    alt 需要工具
        Agent->>Tools: 11. 调用工具
        Tools-->>Agent: 12. 返回结果
        Agent->>LLM: 13. 继续对话
    end
    
    Agent->>TM: 14. 通过回调更新进度
    TM->>API: 15. 推送事件到 SSE 队列
    API-->>Frontend: 16. 实时推送事件
    
    Agent-->>API: 17. 任务完成
    API->>TM: 18. complete_task
    API-->>Frontend: 19. 推送完成事件
```

### 3.2 LLM 调用流程

```mermaid
flowchart TD
    A[用户输入] --> B[Manus Agent]
    B --> C[构建 System Prompt]
    C --> D[构建 Message 列表]
    D --> E[LLM.format_messages]
    E --> F[TokenCounter.count_tokens]
    F --> G{检查 Token 限制}
    G -->|超限| H[抛出 TokenLimitExceeded]
    G -->|正常| I[LLM.ask / ask_tool]
    I --> J{流式传输?}
    J -->|是| K[stream=True]
    J -->|否| L[stream=False]
    K --> M[接收流式响应]
    L --> N[接收完整响应]
    M --> O[更新 Token 计数]
    N --> O
    O --> P{有工具调用?}
    P -->|是| Q[执行工具]
    P -->|否| R[返回结果]
    Q --> B
```

### 3.3 配置加载流程

```mermaid
flowchart LR
    A[启动应用] --> B{config.toml 存在?}
    B -->|是| C[加载用户配置]
    B -->|否| D{config.example.toml 存在?}
    D -->|是| E[加载示例配置]
    D -->|否| F[使用默认配置]
    C --> G[解析 LLM 配置]
    E --> G
    F --> G
    G --> H[初始化 LLM 实例]
    H --> I[创建 Tokenizer]
    I --> J[创建对应 Client]
```

---

## 📁 四、分文件详细讲解

### 4.1 `app.py` - Web 服务入口

**作用**：FastAPI Web 应用主文件，提供完整的 REST API 和 SSE 实时通信。

**输入**：
- HTTP 请求（POST /tasks, GET /tasks/{id}/events）
- 前端页面请求（GET /）

**输出**：
- JSON 响应
- SSE 事件流
- HTML 页面

**关键逻辑**：

```python
# 1. FastAPI 应用初始化
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# 2. TaskManager - 任务管理器
class TaskManager:
    - create_task(): 创建新任务，生成 UUID
    - update_task_step(): 更新任务步骤，推送到 SSE 队列
    - complete_task(): 标记任务完成
    - fail_task(): 标记任务失败

# 3. 核心任务执行函数
async def run_task(task_id: str, prompt: str):
    - 创建 Manus Agent 实例
    - 注册回调函数（on_think, on_tool_execute, on_action, on_run）
    - 使用 SSELogHandler 捕获日志并推送到前端
    - 执行 agent.run(prompt)
    - 完成任务或处理异常

# 4. SSE 事件流
@app.get("/tasks/{task_id}/events")
async def task_events(task_id: str):
    - 返回 StreamingResponse
    - 持续从队列读取事件并推送
    - 支持事件类型：think, tool, act, run, complete, error

# 5. 服务启动
if __name__ == "__main__":
    config = load_config()  # 加载配置
    threading.Timer(3, open_local_browser).start()  # 3秒后打开浏览器
    uvicorn.run(app, host=config["host"], port=config["port"])
```

**API 端点一览**：

| 端点 | 方法 | 功能 |
|------|------|------|
| `/` | GET | 返回前端页面 |
| `/tasks` | POST | 创建新任务 |
| `/tasks` | GET | 获取所有任务列表 |
| `/tasks/{task_id}` | GET | 获取单个任务详情 |
| `/tasks/{task_id}/events` | GET | SSE 事件流 |
| `/download` | GET | 下载文件 |
| `/config/status` | GET | 检查配置状态 |
| `/config/save` | POST | 保存配置 |

---

### 4.2 `app/config.py` - 配置管理系统

**作用**：管理项目的所有配置，支持多模型配置、浏览器配置、搜索引擎配置、沙箱配置等。

**输入**：
- `config/config.toml` 文件

**输出**：
- `Config` 单例对象，包含各类配置信息

**关键逻辑**：

```python
# 1. 单例模式实现
class Config:
    _instance = None
    _lock = threading.Lock()
    _initialized = False
    
    def __new__(cls):  # 线程安全的单例
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

# 2. 配置加载优先级
def _get_config_path():
    # 优先使用 config.toml
    # 回退到 config.example.toml
    # 都不存在则抛出 FileNotFoundError

# 3. 配置数据结构
class AppConfig(BaseModel):
    llm: Dict[str, LLMSettings]        # LLM 配置（支持多模型）
    sandbox: SandboxSettings            # 沙箱配置
    browser_config: BrowserSettings     # 浏览器配置
    search_config: SearchSettings       # 搜索配置
    mcp_config: MCPSettings             # MCP 协议配置
    run_flow_config: RunflowSettings    # 运行流程配置
    daytona_config: DaytonaSettings     # Daytona 配置

# 4. LLM 配置处理
def _load_initial_config():
    # 基础 LLM 配置
    default_settings = {
        "model": ...,
        "base_url": ...,
        "api_key": ... (支持环境变量 DASHSCOPE_API_KEY),
        "max_tokens": ...,
        "temperature": ...,
        "api_type": ...,
        "api_version": ...,
    }
    # 合并覆盖配置（如 [llm.vision]）
```

**配置项说明**：

| 配置类 | 用途 | 关键字段 |
|--------|------|----------|
| `LLMSettings` | LLM 模型配置 | model, base_url, api_key, max_tokens, temperature |
| `BrowserSettings` | 浏览器自动化配置 | headless, disable_security, chrome_instance_path |
| `SearchSettings` | 搜索引擎配置 | engine, fallback_engines, lang, country |
| `SandboxSettings` | Docker 沙箱配置 | use_sandbox, image, memory_limit, cpu_limit |
| `MCPSettings` | MCP 协议配置 | server_reference, servers |
| `ProxySettings` | 代理配置 | server, username, password |

---

### 4.3 `app/llm.py` - LLM 调用封装

**作用**：统一封装大语言模型的调用，支持 OpenAI 兼容 API、Azure OpenAI、Amazon Bedrock，提供 Token 计数、重试机制、流式传输等功能。

**输入**：
- Message 列表（对话历史）
- 可选的 System Messages
- 工具定义列表（用于 function calling）

**输出**：
- LLM 响应文本
- ChatCompletionMessage（包含工具调用信息）

**关键逻辑**：

```python
# 1. TokenCounter - Token 计数器
class TokenCounter:
    # 支持文本、图像、工具调用的 Token 计算
    def count_text(self, text: str) -> int
    def count_image(self, image_item: dict) -> int  # 支持低/中/高细节
    def count_tool_calls(self, tool_calls: List[dict]) -> int
    def count_message_tokens(self, messages: List[dict]) -> int

# 2. LLM 类 - 核心调用封装
class LLM:
    _instances: Dict[str, "LLM"] = {}  # 多实例缓存（按配置名）
    
    def __init__(self, config_name: str = "default"):
        # 根据 api_type 创建不同的 Client
        if api_type == "azure":
            self.client = AsyncAzureOpenAI(...)
        elif api_type == "aws":
            self.client = BedrockClient()
        else:
            self.client = AsyncOpenAI(...)
        
        self.token_counter = TokenCounter(self.tokenizer)

    # 主要方法
    async def ask(messages, ...) -> str:
        # 普通对话请求，支持流式/非流式
        # 1. 格式化消息
        # 2. 计算 Token
        # 3. 检查限制
        # 4. 发送请求
        # 5. 更新 Token 计数
    
    async def ask_with_images(messages, images, ...) -> str:
        # 带图像的对话请求
        # 要求模型在 MULTIMODAL_MODELS 中
    
    async def ask_tool(messages, tools, ...) -> ChatCompletionMessage:
        # 工具/函数调用
        # 计算工具描述的 Token
        # 使用 tool_choice 策略
```

**重试机制**：

```python
@retry(
    wait=wait_random_exponential(min=1, max=60),  # 指数退避
    stop=stop_after_attempt(6),                    # 最多重试 6 次
    retry=retry_if_exception_type(OpenAIError, Exception, ValueError)
)
```

**支持的模型类型**：

| 类型 | 模型示例 | 说明 |
|------|----------|------|
| **推理模型** | o1, o3-mini | 使用 max_completion_tokens |
| **多模态模型** | gpt-4o, claude-3-*, qwen-vl-* | 支持图像输入 |
| **普通模型** | gpt-4o-mini, claude-sonnet | 纯文本 |

---

### 4.4 `app/schema.py` - 数据结构定义

**作用**：定义项目中使用的核心数据结构，包括消息格式、工具调用格式、Agent 状态等。

**关键类**：

```python
# 1. Role - 消息角色枚举
class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"

# 2. ToolChoice - 工具选择策略
class ToolChoice(str, Enum):
    NONE = "none"
    AUTO = "auto"
    REQUIRED = "required"

# 3. AgentState - Agent 执行状态
class AgentState(str, Enum):
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    FINISHED = "FINISHED"
    ERROR = "ERROR"

# 4. Message - 聊天消息
class Message(BaseModel):
    role: ROLE_TYPE
    content: Optional[str]
    tool_calls: Optional[List[ToolCall]]
    name: Optional[str]
    tool_call_id: Optional[str]
    base64_image: Optional[str]
    
    # 便捷方法
    @classmethod
    def user_message(cls, content, base64_image=None)
    def system_message(cls, content)
    def assistant_message(cls, content=None, base64_image=None)
    def tool_message(cls, content, name, tool_call_id, base64_image=None)
    def from_tool_calls(cls, tool_calls, content="", base64_image=None)
    
    def to_dict(self) -> dict  # 转换为 OpenAI API 格式
    def __add__(self, other) -> List["Message"]  # 支持 + 操作

# 5. Memory - 对话记忆
class Memory(BaseModel):
    messages: List[Message] = []
    max_messages: int = 100
    
    def add_message(self, message)  # 添加消息（自动截断）
    def get_recent_messages(self, n)  # 获取最近 n 条消息
    def to_dict_list(self)  # 转换为字典列表
```

---

### 4.5 `app/logger.py` - 日志系统

**作用**：基于 Loguru 的日志系统，支持控制台输出和文件记录。

**关键逻辑**：

```python
def define_log_level(print_level="INFO", logfile_level="DEBUG", name=None):
    global _print_level
    _print_level = print_level
    
    # 生成日志文件名（带时间戳）
    current_date = datetime.now()
    log_name = f"{name}_{formatted_date}" if name else formatted_date
    
    # 移除默认处理器
    _logger.remove()
    # 添加控制台输出（INFO 级别）
    _logger.add(sys.stderr, level=print_level)
    # 添加文件输出（DEBUG 级别）
    _logger.add(PROJECT_ROOT / f"logs/{log_name}.log", level=logfile_level)
    return _logger

# 全局日志实例
logger = define_log_level()
```

**日志级别**：
- 控制台：INFO（默认）
- 文件：DEBUG（记录更详细的信息）

---

### 4.6 `app/exceptions.py` - 异常定义

**作用**：定义项目中使用的自定义异常类。

```python
class ToolError(Exception):
    """工具执行失败时抛出"""

class OpenManusError(Exception):
    """所有 OpenManus 错误的基础异常"""

class TokenLimitExceeded(OpenManusError):
    """Token 限制超出异常（不会被重试机制捕获）"""
```

---

### 4.7 `app/bedrock.py` - Amazon Bedrock 适配层

**作用**：将 OpenAI 风格的 API 调用转换为 Amazon Bedrock 格式，实现模型调用的兼容性。

**关键类**：

```python
# 1. OpenAIResponse - 响应包装器
class OpenAIResponse:
    # 将字典递归转换为对象属性，模拟 OpenAI 响应格式

# 2. BedrockClient - Bedrock 客户端
class BedrockClient:
    def __init__(self):
        self.client = boto3.client("bedrock-runtime")
        self.chat = Chat(self.client)

# 3. ChatCompletions - 核心转换逻辑
class ChatCompletions:
    def _convert_openai_tools_to_bedrock_format(tools):
        # OpenAI function -> Bedrock toolSpec
    
    def _convert_openai_messages_to_bedrock_format(messages):
        # system -> 独立 system prompt
        # user/assistant -> Bedrock messages
        # tool -> toolResult
    
    def _convert_bedrock_response_to_openai_format(bedrock_response):
        # Bedrock response -> OpenAI ChatCompletion 格式
    
    async def _invoke_bedrock(...) -> OpenAIResponse:
        # 非流式调用
    
    async def _invoke_bedrock_stream(...) -> OpenAIResponse:
        # 流式调用，处理 contentBlockDelta 等事件
```

---

### 4.8 `main.py` - 命令行入口

**作用**：提供命令行交互方式运行 Manus 智能体。

```python
async def main():
    parser = argparse.ArgumentParser(description="运行 Manus agent")
    parser.add_argument("--prompt", type=str, ...)  # 可选的命令行参数
    args = parser.parse_args()
    
    agent = await Manus.create()  # 创建 Agent
    prompt = args.prompt if args.prompt else input("请输入你的提示: ")
    await agent.run(prompt)  # 执行任务
    await agent.cleanup()  # 清理资源
```

---

## 🧩 五、核心模块关系图

```mermaid
graph TB
    subgraph "入口层"
        app_py[app.py - Web服务]
        main_py[main.py - CLI]
        run_mcp[run_mcp.py]
        run_flow[run_flow.py]
    end
    
    subgraph "应用层 app/"
        config[config.py<br/>配置管理]
        llm[llm.py<br/>LLM调用]
        schema[schema.py<br/>数据结构]
        logger[logger.py<br/>日志系统]
        exceptions[exceptions.py<br/>异常定义]
        bedrock[bedrock.py<br/>Bedrock适配]
    end
    
    subgraph "智能体层 app/agent/"
        manus[Manus Agent]
        sandbox[Sandbox Agent]
        mcp[MCP Agent]
        data_analysis[Data Analysis Agent]
    end
    
    subgraph "工具层 app/tool/"
        browser[Browser Use Tool]
        search[Search Tools]
        file[File Tools]
        code[Code Tools]
    end
    
    subgraph "外部服务"
        openai[OpenAI API]
        bedrock_svc[Amazon Bedrock]
        azure[Azure OpenAI]
        browser_svc[Playwright 浏览器]
        search_engines[搜索引擎]
    end
    
    app_py --> manus
    main_py --> manus
    run_mcp --> mcp
    run_flow --> manus
    run_flow --> data_analysis
    
    manus --> config
    manus --> llm
    manus --> logger
    manus --> schema
    
    llm --> config
    llm --> exceptions
    llm --> bedrock
    
    manus --> browser
    manus --> search
    
    llm --> openai
    llm --> bedrock_svc
    llm --> azure
    browser --> browser_svc
    search --> search_engines
```

---

## 🚀 六、运行方式

### 6.1 环境准备

```bash
# 1. 创建虚拟环境
uv venv --python 3.12
source .venv/bin/activate  # 或 Windows: .venv\Scripts\activate

# 2. 安装依赖
uv pip install -r requirements.txt

# 3. 安装浏览器驱动（可选）
playwright install
```

### 6.2 配置 LLM

```bash
# 复制配置示例
cp config/config.example.toml config/config.toml

# 编辑配置文件，填入 API 密钥
# config/config.toml
[llm]
model = "gpt-4o"
base_url = "https://api.openai.com/v1"
api_key = "sk-..."
max_tokens = 4096
temperature = 0.0
```

### 6.3 启动方式

```bash
# Web GUI 模式（推荐）
python app.py
# 启动后自动打开浏览器 http://localhost:5172

# 命令行模式
python main.py

# MCP 工具模式
python run_mcp.py

# 多智能体流程模式
python run_flow.py

# 沙箱模式
python sandbox_main.py
```

---

## 📊 七、核心概念解析

### 7.1 Agent 智能体

Agent 是项目的核心组件，负责：
1. **理解用户意图**：通过 LLM 分析用户输入
2. **任务规划**：将复杂任务分解为可执行的步骤
3. **工具选择**：根据任务需求选择合适的工具
4. **执行与迭代**：执行工具、观察结果、继续规划
5. **结果输出**：完成任务并返回结果

### 7.2 Tool 工具

工具是 Agent 执行任务的手段，常见的工具类型：
- **BrowserUseTool**：浏览器自动化（点击、输入、截图等）
- **Search Tools**：搜索引擎（Google、Baidu、DuckDuckGo）
- **File Tools**：文件操作（读写、创建目录等）
- **Code Tools**：代码执行

### 7.3 Memory 记忆

Memory 模块管理对话历史：
- 维护消息列表
- 支持消息数量限制（防止上下文过长）
- 提供最近 N 条消息的快速访问

### 7.4 Token 管理

Token 管理系统用于：
- 计算消息的 Token 数量
- 检查是否超出配置的限制
- 统计累计 Token 使用情况
- 图像 Token 的精确计算（基于尺寸和细节级别）

---

## 🔐 八、安全与最佳实践

### 8.1 API 密钥保护

- API 密钥存储在 `config/config.toml` 中
- 该文件已在 `.gitignore` 中，不会被提交
- 支持通过环境变量 `DASHSCOPE_API_KEY` 读取密钥

### 8.2 浏览器安全

```toml
[browser]
disable_security = true  # 默认禁用浏览器安全功能
# 注意：这是为了让 Agent 能够正常访问各类网站
```

### 8.3 沙箱隔离

```toml
[sandbox]
use_sandbox = false      # 默认不使用沙箱
memory_limit = "512m"    # 内存限制
cpu_limit = 1.0          # CPU 限制
network_enabled = false  # 网络访问控制
```

---

## 📝 九、总结

### 9.1 项目特点

| 特点 | 说明 |
|------|------|
| **简洁设计** | 代码结构清晰，易于理解和扩展 |
| **多模型支持** | 兼容主流 LLM 提供商 |
| **实时交互** | SSE 实现的前后端实时通信 |
| **可观测性** | 完善的日志系统和进度反馈 |
| **灵活配置** | TOML 配置文件支持多场景定制 |

### 9.2 适用场景

- 自动化网页操作
- 数据收集与分析
- 代码生成与调试
- 文档处理
- 复杂任务规划与执行

### 9.3 学习路径

建议按照以下顺序学习项目：

1. **理解配置系统** → `app/config.py`
2. **学习数据结构** → `app/schema.py`
3. **掌握 LLM 调用** → `app/llm.py`
4. **了解 Web 架构** → `app.py`
5. **深入 Agent 逻辑** → `app/agent/manus.py`（需参考原始 OpenManus）
6. **探索工具实现** → `app/tool/`（需参考原始 OpenManus）

### 9.4 技术亮点

1. **单例模式的 Config 类**：线程安全的配置管理
2. **多实例 LLM 缓存**：按配置名缓存 LLM 实例，避免重复创建
3. **Token 精确计算**：支持图像 Token 的精确计算
4. **SSE 实时推送**：将日志系统对接到 SSE，实现前端实时更新
5. **重试机制**：指数退避策略的自动重试
6. **格式转换层**：Bedrock 的 OpenAI 风格适配

---

## 📚 十、参考资料

- **原始项目**：https://github.com/FoundationAgents/OpenManus
- **FastAPI 文档**：https://fastapi.tiangolo.com/
- **OpenAI API**：https://platform.openai.com/docs/api-reference
- **Playwright**：https://playwright.dev/
- **Loguru**：https://github.com/Delgan/loguru

---

*本文档基于 OpenManus-GUI 项目代码分析编写，旨在帮助开发者系统性地理解项目架构和核心实现。*
