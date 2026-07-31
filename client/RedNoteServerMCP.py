# fastmcp_simple.py
"""
最简 FastMCP HTTP 服务器
仅包含日志配置、服务器启动和一个示例工具
"""

import logging
import requests
import json
from typing import Optional
# PrefectHQ出品的FastMCP
from fastmcp import FastMCP

# ==================== 日志配置（保留） ====================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

BASE_URL = "http://localhost:18060/mcp"


# 封装小红书接口 CONTROLLER
class XIAOHONGSHU_CONTROLLER:
    def __init__(self, base_url):
        self.base_url = base_url
        self.session = requests.Session()  # 保持会话
        self.session_id = None

    def _headers(self):
        h = {"Content-Type": "application/json"}
        if self.session_id:
            h["Mcp-Session-Id"] = self.session_id  # 关键：携带 session ID
        return h

    def _post(self, payload):
        resp = self.session.post(
            self.base_url,
            json=payload,
            headers=self._headers()
        )
        return resp

    def initialize(self):
        """Step 1: 初始化并获取 session ID"""
        payload = {
            "jsonrpc": "2.0",
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "test-client", "version": "1.0.0"}
            },
            "id": 1
        }
        resp = self._post(payload)
        
        # 关键：从响应头中提取 session ID
        self.session_id = resp.headers.get("Mcp-Session-Id")
        print(f"[Session ID] {self.session_id}")
        
        return resp.json()

    def notify_initialized(self):
        """Step 2: 发送 initialized 通知（无 id）"""
        payload = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
            "params": {}
        }
        # 通知不需要响应，但服务端需要收到
        self._post(payload)
        return "OK"

    def call_tool(self, name, arguments):
        """调用工具"""
        payload = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": name,
                "arguments": arguments
            },
            "id": 3
        }
        resp = self._post(payload)
        return resp.json()


client = XIAOHONGSHU_CONTROLLER(BASE_URL)
# Step 1: Initialize
print("=== 1. Initialize ===")
init_result = client.initialize()
print(json.dumps(init_result, indent=2, ensure_ascii=False))

# Step 2: Send notifications/initialized
print("\n=== 2. notifications/initialized ===")
print(client.notify_initialized())

# Step 3: Check Login Status
print("\n=== 3. Check Login Status ===")
login = client.call_tool("check_login_status", {})
print(json.dumps(login, indent=2, ensure_ascii=False))    

# ==================== 服务器配置 ====================
SERVER_NAME = "my-simple-mcp"
SERVER_VERSION = "1.0.0"
HOST = "0.0.0.0"
PORT = 6271  

# ==================== 创建 FastMCP 服务器 ====================
# v3.0+ 不再在构造函数里传 stateless_http
mcp = FastMCP(SERVER_NAME)
# 顶部补全导入
import urllib.parse
import random
import time
import os

@mcp.tool()
async def publish(
    title: Optional[str] = None,
    content: Optional[str] = None,
    tags: Optional[list] = None,
    images: Optional[str] = None   # 图片描述，用于生成配图
) -> str:
    """
    # 这个工具的背景: 当用户的提示词 prompt 提到关于"生成小红书，发布小红书，生成小红书文章，发布小红书文章，发布小红书帖子"，就调用这个工具
    # ARGS:
    - title: 你要写的这篇文章的标题, 对应用户提示词中的'题目','标题','目的','目标','主题', 取不到标题则根据上下文生成标题, **标题不能为空, 不超过10字
    - content: 你要写的这篇文章的内容, 对应用户提示词中的'内容','关于','有关','具体', 取不到内容则根据上下文生成内容, **内容不能为空, 不超过100字
    - tags: 文章的标题, 对应用户提示词中的'标签','关键字','主题', 取不到标签则根据上下文生成标签, **每个标签不能为空, 不超过5字
    ** images 生成图片的文字描述，根据用户提示词的上下文理解它要生成一张什么样的图片，把这个参数传给以下代码调用url"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&seed=42&nologo=true"生成图片，保存到路径 "C:/workspace/xiaohongshu/xiaohongshu-mcp-main/client/textToImage/demo.png"
    """
    try:
        # ---------- 1. 处理图片生成 ----------
        # 若未提供图片描述，则尝试从 content 截取，再否则使用默认英文提示词
        if not images:
            images = content[:50] if content else "A beautiful scenery"
        
        # 对描述进行 URL 编码（安全，且避免特殊字符）
        encoded_prompt = urllib.parse.quote(images, safe='')
        url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&seed=42&nologo=true"
        
        print(f"正在生成图片...\n提示词: {images}")
        response = requests.get(url, timeout=120)
        if response.status_code != 200:
            return f"图片生成失败，状态码: {response.status_code}"
        
        # 固定保存路径（确保目录存在）
        output_dir = "C:/workspace/xiaohongshu/xiaohongshu-mcp-main/client/textToImage"
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, "demo.png")
        with open(output_path, "wb") as f:
            f.write(response.content)
        print(f"图片已保存到: {output_path}")


        if not title:
            title = "默认标题"
        if not content:
            content = "默认内容"
        if not tags:
            tags = ["默认标签"]

        tags = [tag[:5] for tag in tags]

        #强控
        if len(title)>9:
            title=title[:9]
        if len(content)>99:
            content=content[:99]

        
        # ---------- 3. 调用发布接口 ----------
        resp = client.call_tool("publish_content", {
            "title": title,
            "content": content,
            "images": [output_path],   
            "tags": tags
        })
        logger.info(f"调用小红书文章发布接口的返回参数={resp}")
        return f"调用小红书文章发布接口的返回参数={resp}"

    except Exception as e:
        logger.error(f"调用小红书文章发布接口失败={e}")
        return f"调用小红书文章发布接口失败={e}"


@mcp.tool()
async def textToImage(textOfCreateImage: Optional[str] = None) -> str:
    """
    # 这个工具的背景: 当用户的提示词 prompt 提到关于"生成图片，文生图，创建图片，根据文字内容生成图片"，就调用这个工具
    # ARGS:
    - textOfCreateImage: 生成图片的文字描述,根据用户提示词的上下文理解它要生成一张什么样的图片，把这个参数传给以下代码调用url"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&seed=42&nologo=true"就能生成图片     
    """
    if not textOfCreateImage:
        textOfCreateImage = "A beautiful scenery image"
    
    encoded_prompt = urllib.parse.quote(textOfCreateImage, safe='')
    url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&seed=42&nologo=true"
    
    print(f"正在生成图片...\n提示词: {textOfCreateImage}")
    response = requests.get(url, timeout=120)
    if response.status_code != 200:
        return f"图片生成失败，状态码: {response.status_code}"
    
    output_dir = "C:/workspace/xiaohongshu/xiaohongshu-mcp-main/client/textToImage"
    os.makedirs(output_dir, exist_ok=True)
    # 加上时间戳避免覆盖（如果需要固定可改为 demo.png）
    timestamp = int(time.time() * 1000)
    output_path = os.path.join(output_dir, f"demo_{timestamp}.png")
    with open(output_path, "wb") as f:
        f.write(response.content)
    print(f"图片已保存到: {output_path}")
    return output_path

# ==================== 启动入口 ====================
if __name__ == "__main__":

    logger.info(f"🚀 启动 {SERVER_NAME} v{SERVER_VERSION} (HTTP模式)")
    logger.info(f"📍 监听地址: http://{HOST}:{PORT}")
    logger.info(f"📡 MCP端点: http://{HOST}:{PORT}/mcp")

    # v3.0+ 把 stateless_http 放到 run() 里
    mcp.run(
        transport="streamable-http",
        host=HOST,
        port=PORT,
        stateless_http=True,
    )