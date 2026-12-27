import jwt, time
secret='my-secret-key'
#用户登录时，发一张独属于用户的token(令牌)
token = jwt.encode({'user_id': 1, 'username': 'xiaoming', 'exp': int(time.time())+3600}, secret, algorithm='HS256')

print(token)
print(jwt.decode(token, secret, algorithms=['HS256']))
#后端拿着用户的token(令牌),以及对应的jwt密钥 解码获取当前用户信息

# import jwt
# t = jwt.encode({'user_id': 1}, 'k1', algorithm='HS256')
# parts = t.split('.')
# parts[1] += 'x'
# fake = '.'.join(parts)
# try:
#     jwt.decode(fake, 'k1', algorithms=['HS256'])
#     print('居然通过了(不可能)')
# except jwt.InvalidTokenError as e:
#     print('被识破:', type(e).__name__)
# # 预期打印：被识破: InvalidSignatureError