# 知行企业知识协同平台｜RAG + 多智能体

[![CI](https://github.com/KuwaedYun/zhixing-agent-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/KuwaedYun/zhixing-agent-platform/actions/workflows/ci.yml)

把企业内部的“知识问答、业务数据查询、工单处理”统一到一个 Agent 平台。

```text
用户 -> FastAPI Agent Runtime -> Supervisor
                           ├─ Knowledge Agent -> Qdrant RAG
                           ├─ Business Agent  -> Spring Boot REST
                           └─ Ticket Agent    -> HITL -> Spring Boot REST
```

Spring Boot 只承载稳定业务与数据写入；模型推理、RAG 和 Agent 状态留在 Python Runtime。

## 模型
- Chat：Qwen3 8B（Ollama OpenAI-compatible API）
- Embedding：Qwen3-Embedding-0.6B（1024 维）

## 启动
```bash
cp .env.example .env
docker compose up -d
cd business-service && mvn spring-boot:run
# 新终端
cd agent-runtime
python -m venv .venv
pip install -e .
uvicorn app.main:app --reload --port 8300
```

导入知识：
```bash
curl -X POST http://localhost:8300/kb/documents -H 'Content-Type: application/json' -d '{"title":"报销制度","text":"差旅报销应在出差结束后10个工作日内提交。","department":"finance"}'
```

问答：
```bash
curl -X POST http://localhost:8300/chat -H 'Content-Type: application/json' -d '{"thread_id":"demo","message":"差旅报销多久内提交？"}'
```
