#1-导包
import json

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

#6-定义函数：获取当前轮次的函数
def get_round_count(session_id):
    return sum(1 for m in get_message(session_id) if m['role'] == 'user')

#7-定义函数：获取键过期剩余时间
def memory_ttl(session_id):
    return r.ttl(_key(session_id))