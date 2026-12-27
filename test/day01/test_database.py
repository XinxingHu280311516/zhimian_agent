from modules.database import query, execute

execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)", ('test_user', 'abc123'))
print(query("SELECT * FROM users"))
# 预期打印：
# [{'id': 1, 'username': 'test_user', 'password_hash': 'abc123', 'created_at': datetime.datetime(2026, 9, 21, ...)}]


content = " OR '1'='1' # "
print(query("SELECT * FROM ai_interview.users WHERE username=%s", (content,)))
# 预期打印：() 空
# 恶意输入被当成普通字符串去比    对用户名，当然查不到 → 注入失败
# 如果用字符串拼接实现，这里会返回整张表（注入成功）