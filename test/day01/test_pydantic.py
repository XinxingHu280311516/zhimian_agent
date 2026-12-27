from pydantic import BaseModel,Field

class Request(BaseModel):
    username:str = Field(...,min_length=3,max_length=32)
    password:str = Field(...,min_length=6,max_length=32)

#请求体
r = Request(username='root',password='<123456789>')
print(r)
print(f'请求校验通过：',r.username)

s=r.model_dump()    #将继承自BaseModel的请求体类，转换成python当中的字典
print(s)
print(type(s))

class User(BaseModel):
    id:int
    name:str = Field(...,min_length=2,max_length=6)
    age:int = Field(ge=0,le=120)
    email:str
    tags:list[str] = []  #列表类
    create_at:str = None


u = User(
    id = 1,
    name = 'Alice',
    age = 18,
    email = 'life@mo.com',
    tags = ['vip','new']
)
print(u)
print(type(u.id))
print(u.model_dump())


def test(req:Request):
    print('接口函数被调用了')
    return {'msg':f'{req.username},{req.password}'}

req = r
print(test(req))

data = {'username':'123456','password':'<PASSWORD>'}
req = Request.model_validate(data)    #将python中的字典转换成pydantic的请求体类对象
print(req)
print(type(req))
