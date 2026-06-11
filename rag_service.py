import os
import wikipedia
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from dotenv import load_dotenv

# Load env variables
load_dotenv()

# Initialize embeddings model
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# Initialize ChromaDB vector store
persist_directory = "./chroma_db"
if not os.path.exists(persist_directory):
    os.makedirs(persist_directory)

vectorstore = Chroma(
    persist_directory=persist_directory,
    embedding_function=embeddings
)

# Initialize Groq LLM
groq_api_key = os.environ.get("GROQ_API_KEY")
if not groq_api_key:
    raise ValueError("GROQ_API_KEY environment variable is not set")

llm = ChatGroq(
    temperature=0,
    groq_api_key=groq_api_key,
    model_name="llama-3.3-70b-versatile"
)

# Custom Prompt Template (LCEL style)
template = """You are an expert AI assistant that uses Wikipedia as its knowledge base.
Use the following pieces of retrieved context to answer the user's question.
If you don't know the answer, or if the answer is not in the context, say "I don't have enough information about that in my knowledge base."
Always cite your sources by mentioning the title of the Wikipedia page.

Context:
{context}

Question: {question}

Helpful Answer:"""

prompt = ChatPromptTemplate.from_template(template)

def fetch_and_index_wikipedia(topic: str) -> str:
    """Fetches a Wikipedia article, chunks it, and indexes it into ChromaDB."""
    try:
        page = wikipedia.page(topic, auto_suggest=False)
        content = page.content
        title = page.title
        url = page.url

        # Split text into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=100,
            length_function=len,
        )
        chunks = text_splitter.split_text(content)

        # Add metadata to each chunk
        metadatas = [{"title": title, "url": url, "source": title} for _ in chunks]

        # Add to vector store
        vectorstore.add_texts(texts=chunks, metadatas=metadatas)
        return f"Successfully indexed Wikipedia article: '{title}' ({len(chunks)} chunks)"

    except wikipedia.exceptions.DisambiguationError as e:
        return f"Disambiguation Error: '{topic}' may refer to: {', '.join(e.options[:5])}. Please be more specific."
    except wikipedia.exceptions.PageError:
        return f"Page Error: No Wikipedia article found for '{topic}'"
    except Exception as e:
        return f"An error occurred while fetching Wikipedia data: {str(e)}"


def format_docs(docs):
    """Format retrieved docs into a single string with source info."""
    formatted = []
    for doc in docs:
        title = doc.metadata.get("title", "Unknown")
        formatted.append(f"[Source: {title}]\n{doc.page_content}")
    return "\n\n---\n\n".join(formatted)


def query_rag_system(query: str) -> str:
    """Queries the RAG system to generate an answer based on indexed context."""
    try:
        retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

        # Retrieve docs first so we can extract sources
        retrieved_docs = retriever.invoke(query)

        if not retrieved_docs:
            return "I don't have any relevant information indexed yet. Please add some topics to the knowledge base first using the sidebar."

        # Format context once
        context_str = format_docs(retrieved_docs)

        # Use prompt directly with explicit values (avoids RunnablePassthrough issues)
        chain = prompt | llm | StrOutputParser()
        answer = chain.invoke({"context": context_str, "question": query})

        # Extract unique sources
        sources = set()
        for doc in retrieved_docs:
            title = doc.metadata.get("title", "Unknown Source")
            url = doc.metadata.get("url", "")
            if url:
                sources.add(f"{title} ({url})")
            else:
                sources.add(title)

        if sources:
            answer += "\n\n📚 Sources: " + " | ".join(sources)

        return answer

    except Exception as e:
        raise RuntimeError(f"RAG query failed: {str(e)}")
