from modules.config import client,VL_MODEL
import base64

#封装调用多模态模型的函数
def recognize_jd_image(image_bytes:bytes,content_type:str='image/png'):
    #1-将传入的二进制格式数据转换成base64编码
    b64 = base64.b64encode(image_bytes).decode()
    prompt = '''
        你是一名招聘信息识别助手。请识别图片中的职位描述(JD)全文，
        完整提取为纯文本输出，保留岗位名称、工作职责、任职要求等信息，
        不要添加任何解释和额外内容。
        如果图片中没有职位描述内容，请只输出：未识别到职位描述
    '''

    completion = client.chat.completions.create(
        model=VL_MODEL,
        messages=[{
            'role':'user',
            'content':[{'type':'image_url',
                        'image_url':{'url':f'data:{content_type};base64,{b64}'}},
                       {'type':'text','text':prompt},
                       ]
        }]
    )

    return (completion.choices[0].message.content or '未识别到图片').strip()