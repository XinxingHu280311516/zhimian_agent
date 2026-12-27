#session_id : 必须包含用户的信息和对应的场次
import uuid

id = uuid.uuid4()
print(id)

id = uuid.uuid4().hex[:12]
user_id = 123
session_id = f'u{user_id}-{id}'
print(id)