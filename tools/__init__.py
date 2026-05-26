"""
TaskMaster Agent Tools
工具集 - Agent可以调用的各种工具函数
"""

import os
import json
import math
import datetime
import requests
from typing import Any, Dict, List


class ToolRegistry:
    """工具注册中心 - 管理所有可用工具"""
    
    def __init__(self):
        self.tools: Dict[str, Dict] = {}
        self._register_default_tools()
    
    def _register_default_tools(self):
        """注册默认工具集"""
        self.register(
            name="calculator",
            description="执行数学计算，支持基本运算和数学函数",
            parameters={
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "数学表达式，如 '2 + 3 * 4' 或 'sqrt(16)'"
                    }
                },
                "required": ["expression"]
            },
            func=self._calculator
        )
        
        self.register(
            name="get_current_time",
            description="获取当前日期和时间",
            parameters={
                "type": "object",
                "properties": {},
                "required": []
            },
            func=self._get_current_time
        )
        
        self.register(
            name="read_file",
            description="读取文件内容",
            parameters={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "要读取的文件路径"
                    }
                },
                "required": ["file_path"]
            },
            func=self._read_file
        )
        
        self.register(
            name="write_file",
            description="写入内容到文件",
            parameters={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "要写入的文件路径"
                    },
                    "content": {
                        "type": "string",
                        "description": "要写入的内容"
                    }
                },
                "required": ["file_path", "content"]
            },
            func=self._write_file
        )
        
        self.register(
            name="list_directory",
            description="列出目录中的文件和子目录",
            parameters={
                "type": "object",
                "properties": {
                    "dir_path": {
                        "type": "string",
                        "description": "目录路径"
                    }
                },
                "required": ["dir_path"]
            },
            func=self._list_directory
        )
        
        self.register(
            name="search_web",
            description="搜索网络信息（模拟）",
            parameters={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词"
                    }
                },
                "required": ["query"]
            },
            func=self._search_web
        )
        
        self.register(
            name="generate_random_number",
            description="生成指定范围的随机数",
            parameters={
                "type": "object",
                "properties": {
                    "min_val": {
                        "type": "integer",
                        "description": "最小值"
                    },
                    "max_val": {
                        "type": "integer",
                        "description": "最大值"
                    }
                },
                "required": ["min_val", "max_val"]
            },
            func=self._generate_random_number
        )
    
    def register(self, name: str, description: str, parameters: Dict, func):
        """注册一个新工具"""
        self.tools[name] = {
            "name": name,
            "description": description,
            "parameters": parameters,
            "func": func
        }
    
    def get_tool_definitions(self) -> List[Dict]:
        """获取所有工具的OpenAI格式定义"""
        return [
            {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["parameters"]
                }
            }
            for tool in self.tools.values()
        ]
    
    def execute(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """执行指定工具"""
        if tool_name not in self.tools:
            return f"错误: 未知工具 '{tool_name}'"
        
        try:
            result = self.tools[tool_name]["func"](**arguments)
            return json.dumps(result, ensure_ascii=False) if isinstance(result, (dict, list)) else str(result)
        except Exception as e:
            return f"工具执行错误: {str(e)}"
    
    # ========== 工具实现 ==========
    
    def _calculator(self, expression: str) -> Dict[str, Any]:
        """安全的数学计算器"""
        import random
        allowed_names = {
            'abs': abs, 'round': round,
            'min': min, 'max': max,
            'sum': sum, 'len': len,
            'sqrt': math.sqrt, 'pow': pow,
            'sin': math.sin, 'cos': math.cos,
            'tan': math.tan, 'log': math.log,
            'pi': math.pi, 'e': math.e,
            'random': random.random,
        }
        
        try:
            result = eval(expression, {"__builtins__": {}}, allowed_names)
            return {"success": True, "expression": expression, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _get_current_time(self) -> Dict[str, str]:
        """获取当前时间"""
        now = datetime.datetime.now()
        return {
            "datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "weekday": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][now.weekday()]
        }
    
    def _read_file(self, file_path: str) -> Dict[str, Any]:
        """读取文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return {"success": True, "content": content[:5000], "truncated": len(content) > 5000}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _write_file(self, file_path: str, content: str) -> Dict[str, Any]:
        """写入文件"""
        try:
            os.makedirs(os.path.dirname(file_path) if os.path.dirname(file_path) else '.', exist_ok=True)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return {"success": True, "message": f"文件已写入: {file_path}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _list_directory(self, dir_path: str) -> Dict[str, Any]:
        """列出目录内容"""
        try:
            items = os.listdir(dir_path)
            files = [f for f in items if os.path.isfile(os.path.join(dir_path, f))]
            dirs = [d for d in items if os.path.isdir(os.path.join(dir_path, d))]
            return {"success": True, "directories": dirs, "files": files}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _search_web(self, query: str) -> Dict[str, Any]:
        """模拟网络搜索"""
        return {
            "success": True,
            "query": query,
            "results": [
                {"title": f"关于 '{query}' 的搜索结果 1", "snippet": "这是一个模拟的搜索结果，实际使用时可以接入真实搜索API。"},
                {"title": f"关于 '{query}' 的搜索结果 2", "snippet": "展示了Agent的信息检索能力。"}
            ]
        }
    
    def _generate_random_number(self, min_val: int, max_val: int) -> Dict[str, Any]:
        """生成随机数"""
        import random
        result = random.randint(min_val, max_val)
        return {"success": True, "min": min_val, "max": max_val, "result": result}
