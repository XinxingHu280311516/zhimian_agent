import json

from modules.config import MAX_INTERVIEW_ROUNDS, TEXT_MODEL, client
from modules.database import query
from modules.redis_client import (
    get_round_count, memory_ttl, save_message, get_message, session_lock
)

# 进入提示词的材料长度上限（字符），防止对话越长 token 爆炸
HISTORY_LIMIT = 30          # 最多带最近 30 条消息
RESUME_LIMIT = 2000         # 简历总结截断
JD_LIMIT = 1500             # JD 截断


#1-定义函数：与大模型的交互
def _call_model(prompt: str) -> str:
    """调一次文本大模型，返回模型的原始回复文本"""
    result = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[{"role": "system", "content": prompt}],
    )
    return result.choices[0].message.content

#2-定义函数：解析大模型输出的json
def _parse_json(text: str) -> dict:
    """容错解析 JSON：截取首个 { 到末个 }；失败返回 None"""
    try:
        start = text.find("{")
        end = text.rfind("}")
        return json.loads(text[start:end + 1])
    except Exception:
        return None

#3-定义函数：获取是所有的短期记忆
def _render_history(messages):
    lines=[]
    for m in messages[-HISTORY_LIMIT:]:
        role,content = m['role'],m['content']
        if role == 'interviewer':
            lines.append(f'面试官提问：{content}')
        elif role == 'user':
            lines.append(f'面试者回答：{content}')
        elif role == 'evaluation':
            lines.append(f"系统点评得分：{content.get('score','?')}:{str(content.get('evaluation',''))}")

#4-定义函数：获取简历和JD信息
def _load_material(resume_id:int,jd_id:int):
    #4.1-查询数据库简历信息
    row = query('select content_text,summary_json from ai_interview.resumes where id=%s',
                (resume_id,),one=True)
    #4.2-处理简历信息
    if row.get('summary_json'):
        resume_text = f"模型总结：{row['summary_json']}"
    elif row.get('content_text'):
        resume_text = f"简历原文：{row['content_text']}"
    else:
        resume_text = '未找到简历'

    #4.3-查询数据库获取JD信息
    jd_row = query('select content_text from ai_interview.jds where id =%s',
                   (jd_id,),one=True)
    if jd_row:
        jd_text = jd_row.get('content_text')
    else:
        jd_text = '未找到JD信息'
    return {'resume_text':resume_text,'jd_text':jd_text}

#########################################  开启面试  ############################################
#整场面试的启动
#1-定义函数：启动面试。需要参数，简历_ID和JD_ID，session_id：包含用户的信息和用户是第几场的面试
def start(session_id:str,resume_id:int,jd_id:int):

    #2-获取简历和JD
    material = _load_material(resume_id,jd_id)

    #3-构建提示词
    prompt = f'''
    你是一位资深的技术面试官，正在对候选人进行模拟面试。
    请根据候选人简历与职位JD，提出第一道面试题。要求：
    1. 只出一道题，题目具体、可口述作答；
    2. 优先考察简历与JD的匹配点，难度适中；
    3. 只输出面试题本身，不要编号、不要任何解释。
    
    候选人简历（节选）：
    {material['resume_text']}
    
    职位JD（节选）：
    {material['jd_text']}
    '''

    #4-调用大模型生成面试题
    question = (_call_model(prompt) or '')

    #5-校验生成的问题，并且做兜底
    if not question:
        question = '请先做个自我介绍，并说说你最有成就感的一个项目。'

    #6-将聊天存入短期记忆redis
    save_message(session_id,'interviewer',question)
    save_message(session_id, "material", {"resume_id": resume_id, "jd_id": jd_id})

    #7-返回数据：问题，session_id，过期时间
    return {
        'session_id':session_id,
        'question':question,
        'memory_ttl':memory_ttl(session_id),
        'round':1
    }



#后续所有面试
#1-定义后续所有的面试函数:需要的参数，session_id,user_input
# 用 SETNX 互斥锁包住整个流程，保证同一会话在多个浏览器并发提交时串行处理
def chat(session_id,user_input):
    with session_lock(session_id):
        #2-获取这个用户的记忆（锁内读取，避免并发读到过期快照）
        messages = get_message(session_id)
        if not messages:
            return {"error": "会话不存在或已过期，请重新开始面试"}

        #3-设置轮数：以面试官已出题数为准（start() 已出第 1 题，故第 1 次 chat 时 round=1）
        round = sum(1 for m in messages if m.get('role') == 'interviewer')

        #4-保存记忆：用户输入
        save_message(session_id,'user',user_input)

        #5-获取这个用户的简历和JD信息
        meta = {}
        for m in messages:
            if m.get('role') == 'material':
                meta = m['content']
                break
        material = _load_material(meta.get("resume_id", 0),meta.get("jd_id", 0))

        #6-构建提示词
        prompt = f'''
        你是一位资深的技术面试官，正在对候选人进行模拟面试。
        候选人刚刚回答了你的上一道面试题。请完成三件事：
        1. evaluation：专业点评候选人的回答，指出亮点与不足；
        2. reference_answer：这道题的参考答案要点；
        3. next_question：结合简历与JD出一道新的面试题（严禁与历史题目重复）。
        
        严格要求：只输出 JSON，禁止输出任何其他内容。JSON 格式：
        {{
          "evaluation": "对候选人回答的专业点评",
          "score": 70,
          "reference_answer": "参考答案要点",
          "next_question": "下一道面试题"
        }}
        score 为 0-100 的整数，代表这道题的回答质量。
        
        候选人简历（节选）：
        {material['resume_text']}
        
        职位JD（节选）：
        {material['jd_text']}
        
        面试对话历史：
        {_render_history(messages)}
        
        候选人刚刚的回答：
        {user_input[:2000]}
        '''

        #7-调用大模型生成一个JSON，JSON需要手动解析
        result = _parse_json(_call_model(prompt))

        #8-判断是否能够获取到JSON
        if not result or 'evaluation' not in result:
            result = {"evaluation": "点评生成异常，请重试本轮",
                      "score": 0,
                      "reference_answer": "",
                      "next_question": ""}

        #9-将点评和新的提问存入redis
        save_message(session_id, "evaluation", {
            "score": result.get("score", 0),
            "evaluation": result.get("evaluation", ""),
            "reference_answer": result.get("reference_answer", ""),
        })

        #10-判断是否是最后一轮，是的话返回最后一轮带只带点评数据
        if round >= MAX_INTERVIEW_ROUNDS:
            return {
                "finished": True,
                "round": round,
                "max_rounds": MAX_INTERVIEW_ROUNDS,
                "score": result.get("score", 0),
                "evaluation": result.get("evaluation", ""),
                "reference_answer": result.get("reference_answer", ""),
                "next_question": "",
                "memory_ttl": memory_ttl(session_id),
            }

        #11-如果大模型输出的问题有误兜底
        next_question = result.get("next_question") or "请继续谈谈你简历中提到的项目难点。"
        save_message(session_id, "interviewer", next_question)

        #12-返回数据
        return {
            "finished": False,
            "round": round,
            "max_rounds": MAX_INTERVIEW_ROUNDS,
            "score": result.get("score", 0),
            "evaluation": result.get("evaluation", ""),
            "reference_answer": result.get("reference_answer", ""),
            "next_question": next_question,
            "memory_ttl": memory_ttl(session_id),
        }

##################################### 恢复面试 ####################################################

#恢复历史聊天记录
def get_history(session_id:str):
    messages = get_message(session_id)
    return {
        'session_id':session_id,
        'messages':messages,
        'round':get_round_count(session_id),
        'max_rounds':MAX_INTERVIEW_ROUNDS,
        'memory_ttl':memory_ttl(session_id)
    }