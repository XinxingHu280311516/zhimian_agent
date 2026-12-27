import pymupdf

doc = pymupdf.open('后端开发简历_胡心星.pdf')
try:
    print(doc)
    for p in doc:
        print(p.get_text())
    content = ''.join(p.get_text() for p in doc)
    print('页数：',doc.page_count)
    print('总字数',len(content))
    print('前100字',content[:100])

finally:
    doc.close()

with pymupdf.open('后端开发简历_胡心星.pdf') as doc:
    if doc.is_encrypted:
        raise ValueError('PDF 文件已经加密，无法解析')
    content = ''.join(p.get_text() for p in doc)
    print(content)
