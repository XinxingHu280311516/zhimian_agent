import hashlib

# b 是 Python 的字节串（bytes）字面量前缀：b"123456" 的类型是 bytes，而不是普通的字符串 str。
# hashlib.sha256() 只接受字节，不接受字符串，所以代码里要加 b。完整链路是：str到bytes再到哈希

print(hashlib.sha256(b'123456').hexdigest())    #假设：存入mysql
print(hashlib.sha256(b'123456').hexdigest())    #假设：用户登陆输入的密码与mysql存入的进行比对

print(hashlib.sha256(b'123457').hexdigest())    #模拟用户输错
print(len(hashlib.sha256(b'45678978978978979897897653789669sdhbifioehkalf').hexdigest()))  #密文长度