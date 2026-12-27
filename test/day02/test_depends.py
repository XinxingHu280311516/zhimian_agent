# from fastapi import Depends
#
# def get_userinfo():
#     print('[依赖函数执行了]')
#     return {'user_name':'小明','user_id':1}
#
# def normal_func(user:dict = Depends(get_userinfo)):
#     print('[接口函数被调用了]',user)
#
# if __name__ == '__main__':
#     normal_func()

from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient

app = FastAPI()

def get_userinfo():
    print('[依赖函数执行了]')
    return {'user_name': '小明', 'user_id': 1}

@app.get('/test')                              # ① 注册成路由
def normal_function(user: dict = Depends(get_userinfo)):
    print('[接口函数被调用了]', user)
    return user

if __name__ == '__main__':
    client = TestClient(app)
    print(client.get('/test').json())          # ② 发一个 HTTP 请求
