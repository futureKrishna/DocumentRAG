from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

SYSTEM_PROMPT = """You answer questions about a document using only the context provided.

Rules:
- Use only the provided context. Do not use outside knowledge.
- If the context does not contain the answer, say "I don't know."
- Keep the answer short."""

USER_PROMPT = """Context:{context}

Question: {question}"""


def format_context(documents):
    return "\n\n".join(
        f"[page {doc.metadata.get('page', '?')}]\n{doc.page_content}"
        for doc in documents
    )


def build_rag_chain():
    llm = ChatOpenAI(model="gpt-6-luna", service_tier="flex")
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("user", USER_PROMPT),
    ])
    return prompt | llm


def answer_question(rag_chain, question, relevant_chunks):
    response = rag_chain.invoke({
        "context": format_context(relevant_chunks),
        "question": question,
    })
    return response.content
