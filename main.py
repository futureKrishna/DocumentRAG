from dotenv import load_dotenv
from llm_integration import build_rag_chain, answer_question
from vector_embedding_database import get_vector_store
from document_embedding import get_embedding_model

TOP_K = 3


def main():
    load_dotenv()
    rag_chain = build_rag_chain()
    # vector store fetched once
    vector_store = get_vector_store(get_embedding_model())

    while True:
        question=input("Enter your query: ")
        if question.strip().lower() == "exit":
            break
        
        # Retrieval: find the chunks most similar to the question
        relevant_chunks = vector_store.similarity_search(question, k=TOP_K)
        # Generation: the LLM answers using only those chunks
        answer = answer_question(rag_chain, question, relevant_chunks)
        print(answer)


if __name__ == "__main__":
    main()
