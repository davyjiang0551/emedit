# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

emEdit 是一个智能电子病历编辑器，目前处于技术验证阶段（PoC）。项目采用前后端分离架构：
- **前端**：React + TypeScript + Tiptap (ProseMirror) 富文本编辑器
- **后端**：Python + FastAPI + SQLite 异步数据库
- **协同编辑**：Yjs + CRDT（预留）
- **AI 接入**：后端代理模式 + 适配器模式（支持 OpenAI / DeepSeek）

## 开发命令

### 前端开发
```bash
cd frontEnd
npm install              # 安装依赖
npm run dev             # 启动开发服务器 (http://localhost:5173)
npm run build           # 构建生产版本
npm run lint            # 代码检查
npm run preview         # 预览构建结果
```

### 后端开发
```bash
cd backEnd
python -m venv venv     # 创建虚拟环境（首次）
source venv/bin/activate  # 激活虚拟环境
pip install -r requirements.txt  # 安装依赖
uvicorn app.main:app --reload  # 启动开发服务器 (http://localhost:8000)
```

**API 文档**：启动后端后访问 http://localhost:8000/docs

## 架构设计

### 模块划分

**前端目录结构**：
- `frontEnd/src/emEdit/` — 编辑器核心组件（工具栏、气泡菜单、斜杠命令、Tiptap 扩展）
- `frontEnd/src/emr/` — EMR 宿主页面（患者列表、就诊记录、顶部导航）
- `frontEnd/src/shared/` — 共享模块（类型定义、工具函数）

**后端目录结构**：
- `backEnd/app/api/` — REST API 路由（patients.py, documents.py）
- `backEnd/app/models/` — SQLAlchemy 数据模型
- `backEnd/app/core/` — 数据库配置和连接
- `backEnd/app/ai/` — AI 接入层（适配器模式，支持多模型）
- `backEnd/app/ws/` — WebSocket 协同编辑（预留）

### 数据模型

核心表结构：
- `Patient` — 患者信息（id, name, gender, age）
- `Encounter` — 就诊记录（id, patient_id, document_id）
- `Document` — 病历文档（id, encounter_id, patient_id, content, version, status）
- `DocumentVersion` — 文档版本历史（id, document_id, version, content, changed_by）

**版本控制机制**：每次保存文档时，自动在 `DocumentVersion` 表中创建新版本记录，实现病历修改的完整审计追踪。

### API 接口

**患者管理**：
- `GET /patients/` — 获取患者列表
- `POST /patients/` — 创建新患者
- `GET /patients/{patient_id}` — 获取患者详情

**文档管理**：
- `GET /documents/{document_id}` — 获取文档内容
- `PUT /documents/{document_id}` — 保存文档（自动创建版本）
- `POST /documents/{document_id}/submit` — 提交文档

**AI 接口**（规划中）：
- `POST /api/ai/icd10/suggest` — ICD-10 编码推荐
- `POST /api/ai/complete/stream` — 病历内容生成（流式输出）

### 前后端交互

**CORS 配置**：后端允许前端跨域访问（开发环境：http://localhost:5173）

**数据流**：
```
用户输入 → EmEdit 组件 → Tiptap 编辑器 → 保存事件 
  → API 调用 → 后端处理 → 数据库存储 → 版本历史记录
```

## 技术约束

### 部署形态
- **纯 Web 服务（B/S）**：医生通过浏览器访问，无需客户端安装
- 一人公司模式，避免复杂运维，优先简单方案

### 编码规范
- **极简优先**：只实现明确需求，不编写多余、预判性逻辑
- **精准改动**：仅修改与当前需求直接相关的代码
- **目标导向**：先制定可量化的验收标准，再开展开发

### 数据安全
- API 接口需 JWT 鉴权（规划中）
- 病历数据只增不改，历史版本永久保留
- API Key 不暴露到前端（AI 调用通过后端代理）

## 参考文档

- **需求文档**：`knowledge/PRD.md` — 产品需求文档 v0.5.0
- **变更日志**：`knowledge/CHANGELOG.md` — 需求变更历史
- **Tiptap 源码**：`tiptap/` — 只读参考，不修改

## 注意事项

1. **不修改 tiptap/ 目录**：这是 Tiptap 源码参考，只读
2. **数据库文件**：`backEnd/emedit.db` 是 SQLite 数据库，不入版本库
3. **虚拟环境**：`backEnd/venv/` 不入版本库
4. **前端构建产物**：`frontEnd/dist/` 不入版本库
