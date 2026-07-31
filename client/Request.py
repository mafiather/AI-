from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
import os

# ========== 1. 配置 LLM ==========
llm = ChatOpenAI(
    model="",
    openai_api_key="",
    openai_api_base="",
    temperature=0
)

# ========== 2. MCP 客户端配置（lifespan 管理生命周期）==========
mcp_tools = []
mcp_client = None
llm_with_tools = llm  # 默认无工具

@asynccontextmanager
async def lifespan(app: FastAPI):
    global mcp_tools, mcp_client, llm_with_tools

    print("🔗 正在连接 MCP 服务器...")
    # ① 显式实例化（不再使用 async with）
    client = MultiServerMCPClient({
        "xiaohongshu": {
            "transport": "streamable_http",
            "url": "http://localhost:6271/mcp",
        }
    })
    mcp_client = client

    try:
        # ② 直接获取工具
        mcp_tools = await client.get_tools()
        print(f"✅ 成功加载 {len(mcp_tools)} 个 MCP 工具: {[t.name for t in mcp_tools]}")

        # 绑定工具到 LLM
        llm_with_tools = llm.bind_tools(mcp_tools) if mcp_tools else llm

        yield  # 服务运行期间保持连接

    finally:
        # ③ 手动关闭连接
        print("🛑 MCP 连接关闭")
        await client.aclose()

# ========== 3. FastAPI 应用 ==========
app = FastAPI(lifespan=lifespan)

# 允许跨域，方便前端页面直接调用
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Request(BaseModel):
    message: str

class Resp(BaseModel):
    resp: str

@app.post("/article", response_model=Resp)
async def writeArticle(req: Request):
    try:
        messages = [
            SystemMessage(content=(
                "你是小红书智能助手。当用户要求生成、发布小红书文章时，"
                "你必须调用 publish 工具完成发布。"
                "参数从用户消息中提取："
                "- title: 标题（不超过10字）"
                "- content: 正文内容（不超过100字）"
                "- tags: 标签列表（每个标签不超过5字）"
            )),
            HumanMessage(content=req.message)
        ]

        # 第一次调用：LLM 自主决策是否调用工具
        ai_msg = await llm_with_tools.ainvoke(messages)

        # 如果 LLM 决定调用工具
        if ai_msg.tool_calls:
            messages.append(ai_msg)
            # 执行所有工具调用
            for tool_call in ai_msg.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call["args"]

                # 找到对应工具并执行
                for tool in mcp_tools:
                    if tool.name == tool_name:
                        result = await tool.ainvoke(tool_args)
                        messages.append(
                            ToolMessage(content=str(result), tool_call_id=tool_call["id"])
                        )
                        break

            # 将工具执行结果传回 LLM，获取最终回复
            final_msg = await llm_with_tools.ainvoke(messages)
            return Resp(resp=final_msg.content)

        # 普通文本回复（无需工具）
        return Resp(resp=ai_msg.content)

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8009)