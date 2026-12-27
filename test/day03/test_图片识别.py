import base64
from modules.jd import recognize_jd_image

b = open('JD.png','rb').read()
print(b)
# s = base64.b64encode(b).decode()
# print(s)
# print('base64长度',len(s))
# print('Data URL 开头','data:image/png;base64,'+s[:30])

# print(recognize_jd_image(b))
