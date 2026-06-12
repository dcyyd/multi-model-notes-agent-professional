from app.retrieval.local_embeddings import local_embeddings
from app.retrieval.splitter import split_text


def test_embedding_dim():
    vector = local_embeddings.embed_query('RAG 智能笔记系统')
    assert len(vector) == 384


def test_splitter():
    chunks = split_text('# 标题\n\n' + '这是测试内容。' * 200)
    assert chunks


if __name__ == '__main__':
    test_embedding_dim()
    test_splitter()
    print('smoke tests passed')
