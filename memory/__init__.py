"""
TaskMaster Agent Memory System
记忆系统 - 支持短期和长期记忆
"""

from typing import List, Dict, Any
from collections import deque
import json
import os


class Memory:
    """Agent记忆管理器"""
    
    def __init__(self, max_short_term: int = 20, persist_path: str = None):
        self.short_term: deque = deque(maxlen=max_short_term)
        self.long_term: List[Dict] = []
        self.persist_path = persist_path
        self._load_memory()
    
    def add_to_short_term(self, role: str, content: str, metadata: Dict = None):
        """添加到短期记忆（对话历史）"""
        entry = {
            "role": role,
            "content": content,
            "metadata": metadata or {}
        }
        self.short_term.append(entry)
    
    def add_to_long_term(self, key: str, value: Any):
        """添加到长期记忆（重要信息）"""
        entry = {"key": key, "value": value}
        self.long_term.append(entry)
        self._save_memory()
    
    def get_short_term(self) -> List[Dict]:
        """获取短期记忆"""
        return list(self.short_term)
    
    def get_long_term(self) -> List[Dict]:
        """获取长期记忆"""
        return self.long_term
    
    def get_context_messages(self) -> List[Dict[str, str]]:
        """获取用于LLM的上下文消息"""
        messages = []
        for entry in self.short_term:
            messages.append({
                "role": entry["role"],
                "content": entry["content"]
            })
        return messages
    
    def search_long_term(self, query: str) -> List[Dict]:
        """搜索长期记忆"""
        results = []
        query_lower = query.lower()
        for entry in self.long_term:
            if query_lower in str(entry["key"]).lower() or query_lower in str(entry["value"]).lower():
                results.append(entry)
        return results
    
    def clear_short_term(self):
        """清空短期记忆"""
        self.short_term.clear()
    
    def _save_memory(self):
        """持久化长期记忆"""
        if self.persist_path:
            os.makedirs(os.path.dirname(self.persist_path), exist_ok=True)
            with open(self.persist_path, 'w', encoding='utf-8') as f:
                json.dump(self.long_term, f, ensure_ascii=False, indent=2)
    
    def _load_memory(self):
        """加载持久化的记忆"""
        if self.persist_path and os.path.exists(self.persist_path):
            try:
                with open(self.persist_path, 'r', encoding='utf-8') as f:
                    self.long_term = json.load(f)
            except:
                self.long_term = []
    
    def get_summary(self) -> str:
        """获取记忆摘要"""
        return f"短期记忆: {len(self.short_term)} 条 | 长期记忆: {len(self.long_term)} 条"
