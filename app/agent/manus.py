"""
Manus Agent - OpenManus 的核心智能体实现
"""
import asyncio
from typing import Dict, Any, Optional, Callable, List

from app.llm import LLM
from app.schema import Message, Memory, Role
from app.logger import logger


class Manus:
    """
    Manus - 一个通用的 AI 智能体
    
    这个智能体能够：
    - 理解自然语言指令
    - 调用 LLM 进行推理
    - 使用工具执行任务
    - 维护对话记忆
    """
    
    def __init__(
        self,
        name: str = "Manus",
        description: str = "一个通用的 AI 智能体",
        llm_config_name: str = "default"
    ):
        self.name = name
        self.description = description
        self.llm_config_name = llm_config_name
        
        # 初始化 LLM
        self.llm = LLM(config_name=llm_config_name)
        
        # 对话记忆
        self.memory = Memory()
        
        # 回调函数
        self.callbacks: Dict[str, List[Callable]] = {
            "on_think": [],
            "on_tool_execute": [],
            "on_action": [],
            "on_run": [],
        }
        
        # 状态
        self.state = "IDLE"
        
        logger.info(f"✨ Manus '{self.name}' 已初始化")
        logger.info(f"📝 描述: {self.description}")
    
    @classmethod
    async def create(cls, **kwargs) -> "Manus":
        """异步创建 Manus 实例"""
        instance = cls(**kwargs)
        return instance
    
    def register_callback(self, event: str, callback: Callable):
        """注册回调函数"""
        if event in self.callbacks:
            self.callbacks[event].append(callback)
            logger.info(f"📡 已注册回调: {event}")
        else:
            logger.warning(f"⚠️ 未知的回调事件: {event}")
    
    async def _trigger_callback(self, event: str, *args, **kwargs):
        """触发回调函数"""
        if event in self.callbacks:
            for callback in self.callbacks[event]:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(*args, **kwargs)
                    else:
                        callback(*args, **kwargs)
                except Exception as e:
                    logger.error(f"❌ 回调执行错误 ({event}): {e}")
    
    async def think(self, prompt: str) -> str:
        """思考：使用 LLM 处理提示"""
        await self._trigger_callback("on_think", f"✨ Manus's thoughts: 正在分析任务...")
        
        # 构建消息
        user_message = Message.user_message(prompt)
        
        # 添加到记忆
        self.memory.add_message(user_message)
        
        # 调用 LLM
        logger.info(f"🧠 Manus 正在思考...")
        response = await self.llm.ask(
            messages=self.memory.messages,
            system_msgs=[Message.system_message(
                f"你是一个有用的 AI 助手，名字叫 {self.name}。"
                f"你的职责是：{self.description}"
            )]
        )
        
        # 添加响应到记忆
        assistant_message = Message.assistant_message(response)
        self.memory.add_message(assistant_message)
        
        return response
    
    async def run(self, prompt: str) -> str:
        """运行智能体执行任务"""
        self.state = "RUNNING"
        logger.info(f"🚀 Manus 开始执行任务: {prompt}")
        
        try:
            await self._trigger_callback("on_run", 0, "任务开始执行...")
            
            # 执行思考
            result = await self.think(prompt)
            
            await self._trigger_callback("on_run", 1, f"任务完成: {result}")
            
            self.state = "FINISHED"
            logger.info(f"✅ Manus 任务完成")
            
            return result
            
        except Exception as e:
            self.state = "ERROR"
            logger.error(f"❌ Manus 执行出错: {e}")
            await self._trigger_callback("on_run", -1, f"执行出错: {str(e)}")
            raise
    
    async def cleanup(self):
        """清理资源"""
        logger.info(f"🧹 Manus '{self.name}' 正在清理资源...")
        self.memory.clear()
        self.state = "IDLE"
        logger.info(f"✨ Manus 清理完成")
    
    def __repr__(self) -> str:
        return f"Manus(name='{self.name}', description='{self.description}', state='{self.state}')"
