#实现一个接口
from fastapi import FastAPI

app = FastAPI(title='AI 模拟模式机器人')

#第一个接口
@app.get('/health')
def health():
    return {'status':'ok','version':'1.0'}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app,host='0.0.0.0',port=8989)