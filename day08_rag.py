# 
documents = [
    {
        "fund_code": "F001",
        "version": "v1",
        "is_current": False,
        "text": "A0|本产品管理费年费率为 0.80%。"
    },
    {
        "fund_code": "F001",
        "version": "v2",
        "is_current": True,
        "text": """A1|管理费年费率为 0.60%，托管费年费率为 0.10%。
A2|本产品每周三开放赎回。"""
    },
    {
        "fund_code": "F002",
        "version": "v1",
        "is_current": True,
        "text": """B1|管理费年费率为 0.40%。
B2|本产品每周五开放赎回。"""
    }
]

# 第一步：将文档分割为段落
def split_documents(documents):
    chunks = []

    for doc in documents:
        for line in doc["text"].splitlines():
            if not line.strip():
                continue

            chunk_id, content = line.split("|", 1)

            chunks.append({
                "chunk_id": chunk_id,
                "fund_code": doc["fund_code"],
                "version": doc["version"],
                "is_current": doc["is_current"],
                "content": content
            })

    return chunks


chunks = split_documents(documents)

# for chunk in chunks:
#     print(chunk)
    
#     - 未传入 version：默认查询现行版本。
# - 传入 version：查询指定版本，不限制 is_current。
# - 没有匹配结果：返回空列表 []。
def search_chunks(chunks, fund_code, keyword, version=None):

    # 1. 按基金过滤
    fund_chunks = [
        c for c in chunks
        if c["fund_code"] == fund_code
    ]

    if not fund_chunks:
        return {
            "status": "FUND_NOT_FOUND",
            "message": "未找到基金",
            "data": []
        }

    # 2. 按版本过滤
    version_chunks = [
        c for c in fund_chunks
        if (c["is_current"] if version is None
            else c["version"] == version)
    ]

    if not version_chunks:
        return {
            "status": "VERSION_NOT_FOUND",
            "message": "未找到对应文档版本",
            "data": []
        }

    # 3. 按关键词检索
    results = [
        c for c in version_chunks
        if keyword in c["content"]
    ]

    if not results:
        return {
            "status": "NO_MATCH",
            "message": "未检索到相关条款",
            "data": []
        }

    return {
        "status": "SUCCESS",
        "message": "检索成功",
        "data": results
    }
# print(search_chunks(chunks, "F001", "管理费"))
# print(search_chunks(chunks, "F999", "管理费"))
# print(search_chunks(chunks, "F001", "管理费", "v3"))
# print(search_chunks(chunks, "F002", "托管费"))
