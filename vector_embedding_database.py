from langchain_chroma import Chroma


def get_vector_store(embedding_model):
    return Chroma(
        collection_name="pdf_chunks",
        embedding_function=embedding_model,
        persist_directory="./chroma_langchain_db",
    )


def make_chunk_id(file_id, chunk, index):
    page = chunk.metadata.get("page", 0)
    return f"{file_id}-page-{page}-chunk-{index}"


def add_chunks(vector_store, chunks, file_id):
    ids = []

    for index, chunk in enumerate(chunks):
        ids.append(make_chunk_id(file_id, chunk, index))
        chunk.metadata["file_id"] = str(file_id)
    vector_store.add_documents(
        documents=chunks,
        ids=ids
    )
