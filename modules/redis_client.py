#1-导包
import json
import time
import uuid
from contextlib import contextmanager

import redis
from modules.config import REDIS_HOST,REDIS_DB,REDIS_PORT,REDIS_PASSWORD

#2-创建链接对象
r = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    password=REDIS_PASSWORD,
    decode_responses=True
)
#设置短期记忆有效时间
MEMORY_TTL = 24*3600

#3-定义函数：获取redis的键名，session_id应该含有用户的信息和用户的会话轮次信息
def _key(session_id):
    return f'interview:{session_id}:messages'

#4-定义函数：保存记忆的函数
def save_message(session_id,role,content):
    r.rpush(_key(session_id),json.dumps({'role':role,'content':content},ensure_ascii=False))
    r.expire(_key(session_id),MEMORY_TTL)

#5-定义函数：获取记忆的函数
def get_message(session_id):
    data = r.lrange(_key(session_id),0,-1)
    return [json.loads(item) for item in data]

#6-定义函数：获取当前轮次（以面试官已出题数为准，避免并发时 user 消息交错导致轮次虚增）
def get_round_count(session_id):
    return sum(1 for m in get_message(session_id) if m['role'] == 'interviewer')

#7-定义函数：获取键过期剩余时间
def memory_ttl(session_id):
    return r.ttl(_key(session_id))


# ############################# 单会话互斥锁 #############################
SESSION_LOCK_TTL = 180  # 锁最长持有时间（秒），需大于一次大模型调用耗时
SESSION_LOCK_WAIT = 5   # 并发请求最多等待（秒），超时后返回“会话繁忙”


class SessionBusyError(RuntimeError):
    """同一会话已有请求正在处理，等待超时"""


def _lock_key(session_id):
    return f'interview:lock:{session_id}'


@contextmanager
def session_lock(session_id, ttl=SESSION_LOCK_TTL, wait=SESSION_LOCK_WAIT):
    """
    用 SETNX 实现同一 session_id 的互斥锁，包住整个 chat() 流程：
    1. value 为随机 token，避免锁超时后被别的请求持有时误删；
    2. 释放时用 Lua 脚本原子校验 token 再删除；
    3. 并发请求短暂等待，实现同会话串行处理，等待超时抛 SessionBusyError。
    """
    key = _lock_key(session_id)
    token = uuid.uuid4().hex
    deadline = time.monotonic() + wait
    while True:
        if r.set(key, token, nx=True, ex=ttl):
            break
        if time.monotonic() >= deadline:
            raise SessionBusyError('该会话正在处理中，请稍后重试')
        time.sleep(0.1)
    try:
        yield
    finally:
        try:
            r.eval(
                "if redis.call('get', KEYS[1]) == ARGV[1] then "
                "return redis.call('del', KEYS[1]) else return 0 end",
                1, key, token,
            )
        except Exception:
            # 锁已自然过期或 Redis 临时不可用，不应影响已完成的业务结果
            pass