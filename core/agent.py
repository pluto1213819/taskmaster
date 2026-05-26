"""
TaskMaster Agent Core
核心Agent实现 - 任务规划与执行
"""

import json
import sys
import os
from typing import List, Dict, Any, Optional
from openai import OpenAI

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import ToolRegistry
from memory import Memory


class TaskMasterAgent:
    """任务规划与执行Agent"""
    
    SYSTEM_PROMPT = """你是一个智能任务规划助手 TaskMaster。你的核心能力是：

1. **任务分解**: 将复杂任务分解为可执行的子任务步骤
2. **工具使用**: 调用可用工具来完成具体操作
3. **推理思考**: 分析问题，做出合理决策
4. **记忆管理**: 记住重要信息，用于后续任务

## 工作流程
1. 理解用户需求
2. 制定执行计划（如果任务复杂）
3. 逐步执行，必要时调用工具
4. 总结结果并回复用户

## 响应格式
- 如果需要使用工具，返回工具调用
- 如果任务完成，返回清晰的结果总结
- 如果需要更多信息，向用户提问

请用中文回复，保持专业且友好的语气。"""

    def __init__(self, api_key: str, model: str = "deepseek-chat", api_base: str = "https://api.deepseek.com/v1"):
        self.client = OpenAI(
            api_key=api_key,
            base_url=api_base
        )
        self.model = model
        self.tools = ToolRegistry()
        self.memory = Memory(max_short_term=30)
        self.max_iterations = 10
    
    def chat(self, user_message: str, stream: bool = True) -> str:
        """与Agent对话"""
        # 添加用户消息到记忆
        self.memory.add_to_short_term("user", user_message)
        
        # 构建消息列表
        messages = [{"role": "system", "content": self.SYSTEM_PROMPT}]
        messages.extend(self.memory.get_context_messages())
        
        # 获取工具定义
        tool_definitions = self.tools.get_tool_definitions()
        
        # Agent循环
        iteration = 0
        final_response = ""
        
        while iteration < self.max_iterations:
            iteration += 1
            
            # 调用LLM
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tool_definitions,
                tool_choice="auto",
                stream=False  # 工具调用时不能用stream
            )
            
            message = response.choices[0].message
            
            # 检查是否有工具调用
            if message.tool_calls:
                # 添加assistant消息到上下文
                messages.append(message)
                
                # 执行每个工具调用
                for tool_call in message.tool_calls:
                    func_name = tool_call.function.name
                    func_args = json.loads(tool_call.function.arguments)
                    
                    print(f"  [调用工具] {func_name}({func_args})")
                    
                    # 执行工具
                    result = self.tools.execute(func_name, func_args)
                    
                    # 添加工具结果到消息
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result
                    })
                    
                    # 保存到记忆
                    self.memory.add_to_short_term(
                        "system",
                        f"工具 {func_name} 返回: {result[:200]}",
                        {"tool": func_name}
                    )
            else:
                # 没有工具调用，返回最终响应
                final_response = message.content
                break
        
        # 添加assistant响应到记忆
        self.memory.add_to_short_term("assistant", final_response)
        
        return final_response
    
    def plan_task(self, task: str) -> List[str]:
        """为复杂任务生成执行计划"""
        planning_prompt = f"""请为以下任务制定详细的执行计划。
        
任务: {task}

请返回一个JSON数组，包含具体的执行步骤。每个步骤应该是简洁明了的一句话。
只返回JSON数组，不要其他内容。

示例格式: ["步骤1: ...", "步骤2: ...", "步骤3: ..."]"""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": planning_prompt}],
            response_format={"type": "json_object"}
        )
        
        try:
            result = json.loads(response.choices[0].message.content)
            if isinstance(result, dict) and "steps" in result:
                return result["steps"]
            elif isinstance(result, list):
                return result
            return [str(result)]
        except:
            return ["无法解析计划，请直接描述任务"]
    
    def get_memory_summary(self) -> str:
        """获取记忆摘要"""
        return self.memory.get_summary()
