import hashlib,time,jwt
from modules.config import JWT_EXPIRE_HOURS,JWT_SECRET
from fastapi.security import HTTPAuthorizationCredentials,HTTPBearer
from fastapi import Depends, HTTPException
from modules.database import query

#创建一个"从请求头里解析 Bearer Token"的依赖对象，存成模块内部使用的 _bearer
_bearer = HTTPBearer(auto_error=False)

#1-将密码明文转换成密文：封装成函数
def hash_password(password:str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

#2-生成一个用户的JWT 令牌：封装成一个函数
def create_token(user_id:int,user_name:str) -> str:
    '''
    签发一条token需要的内容有：payload载荷 里面放三个东西：1-userid 2-username -我是谁 3-过期时间
    :param user_id:
    :param user_name:
    :return: token字符串
    '''
    payload = {'user_id':user_id,'user_name':user_name,'exp':int(time.time())+JWT_EXPIRE_HOURS*3600}
    return jwt.encode(payload,JWT_SECRET,algorithm='HS256')

#3-验证token
def get_current_user(credentials:HTTPAuthorizationCredentials = Depends(_bearer)):
    #3.1-检验有没有token
    if credentials is None:
        raise HTTPException(status_code=401, detail="未登录或令牌格式错误")
    #先判断认证信息是否存在，不存在就 raise 报错；存在就从 credentials 对象里取出真正的 token 字符串。
    token = credentials.credentials
    #3.2-验证对不对，有没有过期
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="令牌已过期，请重新登录")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="无效令牌")
    #3.3-查询用户是否在数据库中真实存在
    user = query("SELECT id, username FROM users WHERE id=%s", (payload["user_id"],), one=True)
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    return user


if __name__ == '__main__':
    print(hash_password('123456'))
    print(create_token(12,'admin'))


