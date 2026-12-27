#1-导入相关模块以及库
import hmac
import json
import os.path
import uuid

from fastapi import FastAPI,Depends,HTTPException,UploadFile,File,Form
from pydantic import BaseModel,Field
from starlette.responses import FileResponse
from starlette.staticfiles import StaticFiles

from modules.auth import create_token,get_current_user,hash_password
from modules.database import execute,query
from modules.resume import MAX_PDF_SIZE,extract_pdf_text,summarize_resume
from modules.jd import recognize_jd_image
from modules.intetviewer import start,chat,get_history
from modules.redis_client import SessionBusyError

#牵制动作：创建fastapi的app对象
app = FastAPI(title='AI 智面')

#前置动作：创建数据模型
class RegisterRequest(BaseModel):
    username:str = Field(...,min_length=2,max_length=20)
    password: str = Field(..., min_length=6, max_length=30)

class LoginRequest(BaseModel):
    username:str
    password:str

class ResumeAnalyzeRequest(BaseModel):
    resume_id : int

class StartRequest(BaseModel):
    resume_id : int
    jd_id : int

class ChatRequest(BaseModel):
    session_id:str = Field(...,min_length=8)
    user_input:str = Field(...,min_length=2)

#1-实现探活接口
@app.get('/health')
def health():
    return {'status':'ok','version':'1.0'}

#2-实现注册接口
@app.post('/api/register')
def register(req:RegisterRequest):
    '''
    注册：1-查重，2-生成哈希（密码哈希)3-入库，密码入库时一定不能传入明文
    :param req:
    :return:
    '''
    if query('select id from ai_interview.users where username=%s',(req.username,),one=True):
        raise HTTPException(status_code=400,detail='用户名已经存在')
    user_id = execute('insert into ai_interview.users (username,password_hash) values (%s,%s)',
                      (req.username,hash_password(req.password))
                      )
    return {'message':'注册成功，请登录','user_id':user_id}

#3-实现登陆接口
@app.post('/api/login')
def login(req:LoginRequest):
    '''
    用户输入账号密码进行登陆：1-使用用户输入的账号去数据库查找 2-比对密码密文是否一致,hmac.compare_digest防止恒定时间比较(防止时序攻击)
    :param req:
    :return:
    '''
    user = query('select * from ai_interview.users where username=%s',
                 (req.username,),one=True)
    if not user or not hmac.compare_digest(
        hash_password(req.password),user['password_hash']
    ):
        raise HTTPException(status_code=400,detail='用户名或密码错误')
    return {'token':create_token(user['id'],user['username']),
            'user_id':user['id'],'username':user['username']}


#4-校验鉴权
@app.get('/api/me')
def me(user:dict = Depends(get_current_user)):
    return user

#5-上传简历并解析接口
@app.post('/api/resume/upload')
async def resume_upload(file:UploadFile=File(...),user:dict = Depends(get_current_user)):
    #5.1-校验是否是PDF文件
    #5.2-校验文件名是否为空和文件内容是否为空
    if not file.filename or not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400,detail='只支持 PDF类 文件')
    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400,detail='上传文件为空')

    #5.3-校验文件大小
    if len(pdf_bytes) > MAX_PDF_SIZE:
        raise HTTPException(status_code=400,detail='上传的文件超过 10MB')

    #5.4-解析
    try:
        text = extract_pdf_text(pdf_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400,detail=str(e))
    except Exception:
        raise HTTPException(status_code=400,detail='PDF 解析失败')
    if len(text) < 30:
        raise HTTPException(status_code=400,detail='未能从PDF中提取出足够的文字(可能是扫描件/图片类型简历)')

    #5.5-数据入库
    resume_id = execute(
        'insert into ai_interview.resumes (user_id,filename,content_text) values (%s,%s,%s)',
        (user['id'],file.filename,text),
    )

    #5.6-返回数据
    return {"resume_id": resume_id, "filename": file.filename,
            "text_length": len(text), "text_preview": text[:200]}

#6-简历分析接口：要鉴权
@app.post('/api/resume/summary')
def resume_analyze(req:ResumeAnalyzeRequest,user:dict=Depends(get_current_user)):
#6.1-获取简历的内容：使用MySQL查找对应用户的简历
    row=query('select id , content_text , summary_json from ai_interview.resumes where id=%s and user_id=%s',
          (req.resume_id,user['id']),one=True)
#6.1.1-如果row为空表示没有这份简历
    if not row:
        raise HTTPException(status_code=404,detail='简历不存在')

#6.2-调用大模型做分析
    try:
        summary = summarize_resume(row['content_text'])
    except Exception as e:
        raise HTTPException(status_code=502,detail=f'模型总结失败：服务器繁忙：{str(e)}')

#6.3-将分析的结果存入数据库
    execute('update ai_interview.resumes set summary_json=%s where id=%s',
            (json.dumps(summary,ensure_ascii=False),row['id']))

#6.4-返回数据给调用方
    return {'resume_id':row['id'],'summary':summary}


#7-展示所有的简历列表
@app.get('/api/resume/list')
def resume_list(user:dict = Depends(get_current_user)):
    #7.1-查询用户的简历
    row = query('select id , filename , content_text , summary_json , char_length(content_text) as text_length, created_at from ai_interview.resumes where user_id=%s order by id desc',
                (user['id'],))
    # 7.2-返回数据给调用方
    return {'items':row}


#8-JD的上传和保存：文本，图片  鉴权（判断是哪个用户）
@app.post('/api/jd/save')
async def jd_save(content:str = Form(default=''),file:UploadFile=File(default=None),user:dict = Depends(get_current_user)):
    #8.1-先处理文本的JD
    content = (content or '').strip()
    #如果是图片的形式数据，使用一个变量来接收
    image_bytes = b''

    #8.2-图片形式上传：检验file是否有内容，filename是否为空，类型是不是图片形式
    if file is not None and file.filename:
        if not file.filename.lower().endswith(('.png','.jpg')):
            raise HTTPException(status_code=400,detail='只支持.png 和 .jpg类型图片')

        # 8.3-获取图片的二进制内容
        image_bytes = await file.read()

        #8.4-判断大小是否合适，是否有效
        if len(image_bytes) > 10*1024*1024:
            raise HTTPException(status_code=400,detail='图片过大，不允许超过 10MB')

    #8.5-交给大模型做识别
    if image_bytes:
        try:
            content = recognize_jd_image(image_bytes,file.content_type or 'image/png')
        except Exception as e:
            raise HTTPException(status_code=502,detail=f'JD 识别失败：{str(e)}')
        #定义一个来源变量
        source = 'image'
    elif content:
        source = 'text'

    #8.6-识别的内容是否有效
    else:
        raise HTTPException(status_code=400,detail='请上传JD的文本或者图片信息')
    if len(content) < 10 or '未识别到图片' in content:
        raise HTTPException(status_code=400,detail='未识别到足的JD信息')
    #8.7-保存入库
    jd_id = execute('insert into ai_interview.jds (user_id,source,content_text) values (%s,%s,%s)',
                    (user['id'],source,content),)

    #8.8-返回数据给调用方
    return {"jd_id": jd_id, "source": source, "content": content}

#9-JD的列表展示接口
@app.get('/api/jd/list')
def jd_list(user:dict = Depends(get_current_user)):
    #从数据库中查用户JD信息
    rows = query('select id,source,content_text,char_length(content_text) from ai_interview.jds where user_id=%s order by id desc ',
                (user['id'],)),
    return {'items':rows}

#10-开启一场面试
@app.post('/api/interview/start')
def intervier_start(req : StartRequest,user : dict = Depends(get_current_user)):
    #10.1-查询简历信息
    resume_row = query('select id from ai_interview.resumes where id=%s and user_id=%s',
                       (req.resume_id,user['id']),one=True
                       )
    if not resume_row:
        raise HTTPException(status_code=400,detail='简历不存在')

    #10.2-查询JD信息
    jd_row = query('select id from ai_interview.jds where id=%s and user_id=%s',
                       (req.jd_id, user['id']), one=True
                       )
    if not jd_row:
        raise HTTPException(status_code=400,detail='JD不存在')

    #10.3-构建当前用户的session_id
    session_id = f"u{user['id']}-{uuid.uuid4().hex[:12]}"

    #10.4-调用start函数，开启一场面试
    return start(session_id,req.resume_id,req.jd_id)

#11-后续的面试
@app.post('/api/interview/chat')
def interview_chat(req:ChatRequest,user:dict = Depends(get_current_user)):
    #11.1-校验session_id是否正确
    if not req.session_id.startswith(f"u{user['id']}"):
        raise HTTPException(status_code=400,detail='无权访问该会话')

    #11.2-调用chat函数实现后续面试（同会话串行，超时返回 409 让前端提示稍后重试）
    try:
        return chat(req.session_id,req.user_input)
    except SessionBusyError as e:
        raise HTTPException(status_code=409,detail=str(e))

#12-恢复对话
@app.get('/api/interview/history')
def interview_history(session_id : str,user : dict = Depends(get_current_user)):
    # 12.1-校验session_id是否正确
    if not session_id.startswith(f"u{user['id']}"):
        raise HTTPException(status_code=400, detail='无权访问该会话')
    return get_history(session_id)


#13-将前端集成到后端
'''
static/
   1-index.html:前端页面骨架，所有的界面元素设计
   2-app.js:前端页面的大脑，负责所有的接口逻辑调用，状态管理
   3-style.css：前端页面的布局美化
'''
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')

#13.1-接口前端页面
@app.get('/')
def index():
    return FileResponse(os.path.join(STATIC_DIR,'index.html'))

#13.2-将前端资源挂载
app.mount('/',StaticFiles(directory=STATIC_DIR),name='static')


#启动整个app
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app,host='0.0.0.0',port=8989)
