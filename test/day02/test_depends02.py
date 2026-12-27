from fastapi import FastAPI,Depends,HTTPException,Header
from pydantic import BaseModel,Field


app = FastAPI(title='AI Agent')

class TestRequest(BaseModel):
    user_name : str = Field(...,min_length=2)
    user_id : str = Field(...,min_length=6)

def auth(token : str = Header(default ='')):
    print('[依赖函数执行了]收到的token =',repr(token))
    if token != 'abc':
        raise HTTPException(status_code=401,detail='token 不对')
    return {'user_name':'小明','user_id':1}

@app.post('/test')
def test(request : TestRequest,user:dict = Depends(auth)):
    print('[接口函数执行了]')
    return {'msg':f"{user['user_name'] }提交登陆了 {request.user_name}"}

@app.post('/testRequest')
def test(user:dict = Depends(auth)):
    print('[接口函数执行了]')
    return {'msg':f"{user['user_name'] }提交登陆了"}

@app.post('/testRequestBody')
def test(request : dict,user:dict = Depends(auth)):
    print('[接口函数执行了]')
    return {'msg':f"{user['user_name'] }提交登陆了{request}"}

@app.post('/testRequestHeader')
def test(request : dict):
    print('[接口函数执行了]')
    return {'msg':f"提交登陆了{request}"}

if __name__ == '__main__':
    import uvicorn
    print('[接口函数执行了]')
    uvicorn.run(app,host='0.0.0.0',port=8989)
