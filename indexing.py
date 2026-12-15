from dotenv import load_dotenv
from document_loader import load_pdf
from document_chunking import perform_chunking
from vector_embedding_database import get_vector_store,add_chunks
from document_embedding import get_embedding_model

DOCUMENT_PATH = "/Users/god_krishna/Downloads/testingpdfbro.pdf"

def indexed_vectorDb():
    load_dotenv()

    # Indexing: load -> chunk -> embed and store
    documents = load_pdf(DOCUMENT_PATH)
    chunks = perform_chunking(documents)
    vector_store = get_vector_store(get_embedding_model())
    add_chunks(vector_store, chunks)
    print("indexing completed")
    
if __name__ == "__main__":
    indexed_vectorDb()