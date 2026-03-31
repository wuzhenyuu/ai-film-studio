# 🎬 AI Film Studio

**可视化 AI 电影创作工作流工具**

一步步完成从剧本到镜头视频的自动化生成流程，支持多模型、多平台灵活配置。

---

## ✨ 核心功能

- **🎨 可视化节点编辑器** - 拖拽式工作流搭建，所见即所得
- **🔄 无限画布** - 无边界画布，自由缩放平移（10%~300%）
- **🤖 多模型支持** - OpenAI、DeepSeek、火山引擎、Google Gemini 等
- **🖼️ 多平台图片生成** - 火山引擎 Seedream、Google Imagen、ComfyUI
- **🎥 视频生成** - 火山引擎 Seedance、Google Veo、ComfyUI
- **💾 自动保存** - SQLite 数据库持久化，刷新不丢失
- **⚡ 实时状态推送** - WebSocket 实时更新节点执行状态

---

## 📦 快速开始

### 1. 环境要求

- Python 3.10+
- 现代浏览器（Chrome / Edge / Firefox）

### 2. 安装依赖

```bash
# 克隆项目
git clone https://github.com/你的用户名/ai-film-studio.git
cd ai-film-studio

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 启动服务

```bash
python app.py
```

看到以下输出表示启动成功：

```
==================================================
AI Film Studio 启动成功！
数据库: data/project.db
请在浏览器打开: http://127.0.0.1:5000
WebSocket: 已启用
==================================================
```

### 4. 打开界面

浏览器访问 `http://127.0.0.1:5000`

---

## 🎯 使用流程

### 工作流概览

```
[剧本输入] → [分镜生成] → [图片描述生成] → [关键帧生成] → [镜头视频生成]
    ↓            ↓              ↓               ↑
[角色输入] ─────────────────────────────────────┘
[环境输入] ↗
```

### 基本操作

| 操作 | 说明 |
|------|------|
| **添加节点** | 点击工具栏按钮 |
| **连线** | 从输出端口（右侧蓝点）拖动到输入端口（左侧蓝点） |
| **平移画布** | 拖拽空白区域 |
| **缩放画布** | 滚轮缩放 / 右下角缩放控制器 |
| **编辑节点** | 双击节点或点击「编辑」按钮 |
| **执行节点** | 在节点详情中点击「执行生成」 |

### 节点状态说明

| 颜色 | 状态 | 说明 |
|------|------|------|
| 🔘 灰色 | 未执行 | 等待执行 |
| 🟡 黄色 | 生成中 | 正在调用 API |
| 🟢 绿色 | 待审核 | 生成完成，需人工确认 |
| 🔵 蓝色 | 已通过 | 结果已锁定，下游可用 |
| 🔴 红色 | 失败 | 查看错误日志后重试 |

---

## ⚙️ API 配置

点击界面右上角「⚙ 设置」按钮配置：

### LLM（大语言模型）

| 平台 | API 地址 | 模型示例 |
|------|---------|---------|
| OpenAI | `https://api.openai.com/v1` | gpt-4o |
| DeepSeek | `https://api.deepseek.com/v1` | deepseek-chat |
| 火山引擎 | `https://ark.cn-beijing.volces.com/api/v3` | 你的 Endpoint ID |
| Google | `https://generativelanguage.googleapis.com/v1beta` | gemini-2.0-flash |

### 图片生成预设

点击「🎛 预设」配置火山引擎/Google 图片生成参数：

- **火山引擎**：API Key + Endpoint ID
- **Google AI Studio**：API Key + 模型 + 宽高比

### 视频生成预设

同上，支持火山引擎 Seedance 和 Google Veo。

---

## 🔧 高级功能

### 缩放控制器

画布右下角提供缩放控制：

- **+** 放大
- **−** 缩小
- **⊡** 自动适应所有节点
- **⟲** 重置视图

### WebSocket 实时更新

节点执行状态通过 WebSocket 实时推送到前端，无需手动刷新。

### 数据库持久化

所有项目数据保存在 `data/project.db`（SQLite），支持：

- 断电恢复
- 多项目管理
- 历史版本追溯

---

## 📁 项目结构

```
ai-film-studio/
├── app.py                 # 主程序入口
├── requirements.txt       # Python 依赖
├── models/               # 数据模型
│   ├── database.py       # 数据库连接
│   └── project.py        # 项目 CRUD
├── routes/               # API 路由
│   ├── generate.py       # 生成 API
│   ├── state.py          # 状态 API
│   ├── node.py           # 节点 API
│   └── file.py           # 文件 API
├── services/             # 业务服务
│   ├── llm.py           # LLM 调用
│   ├── image_gen.py     # 图片生成
│   ├── video_gen.py     # 视频生成
│   └── websocket.py     # WebSocket 服务
├── static/               # 前端静态文件
│   ├── index.html       # 主页面
│   ├── style.css        # 样式
│   ├── editor.js        # 编辑器核心
│   └── nodes.js         # 节点定义
└── data/                 # 数据目录（自动创建）
    └── project.db       # SQLite 数据库
```

---

## ❓ 常见问题

**Q: 启动报错 `ModuleNotFoundError`？**

确保已激活虚拟环境并安装依赖：
```bash
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

**Q: 调用 LLM 报错 401？**
- 检查 API Key 是否正确
- 检查 API 地址是否匹配你的服务商
- 火山引擎需要使用 Endpoint ID 作为模型名

**Q: 图片/视频生成失败？**
- 检查预设中的 API Key 和 Endpoint ID
- 查看节点详情中的错误日志
- 确保账户余额充足

**Q: 关闭后数据还在吗？**

在！所有数据保存在 `data/project.db` 数据库中。

**Q: 如何使用 ComfyUI？**

1. 启动本地 ComfyUI（默认 `http://127.0.0.1:8188`）
2. 在设置中填写 ComfyUI 地址
3. 导出 Workflow API 格式粘贴到节点中

---

## 📜 开源协议

本项目基于 **MIT 协议** 开源，可自由使用、修改、分发，但需保留原作者版权声明。

---

## ⚠️ 免责声明

- 本工具仅作为创作辅助，不保证生成内容质量
- 使用第三方 API 产生的费用由用户自行承担
- 请遵守各平台的使用条款和当地法律法规

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

**如果觉得有帮助，请给个 ⭐ Star 支持一下！**