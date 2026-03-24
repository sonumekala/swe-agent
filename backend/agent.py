"""
APEX - AI Software Engineer Agent
Core agent engine using LangChain + Claude
"""

import os
import re
import json
import hashlib
from pathlib import Path
from typing import Optional

from langchain_anthropic import ChatAnthropic
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import tool
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, TextFileLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter

# ─── Vector Store (RAG) ──────────────────────────────────────────────────────

VECTOR_DIR = Path("./vector_store")
DOCS_DIR   = Path("./uploaded_docs")
DOCS_DIR.mkdir(exist_ok=True)
VECTOR_DIR.mkdir(exist_ok=True)

_embeddings = None
_vectorstore = None

def get_embeddings():
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name="all-MiniLM-L6-v2",
            model_kwargs={"device": "cpu"},
        )
    return _embeddings

def get_vectorstore():
    global _vectorstore
    if _vectorstore is None:
        _vectorstore = Chroma(
            collection_name="apex_docs",
            embedding_function=get_embeddings(),
            persist_directory=str(VECTOR_DIR),
        )
    return _vectorstore

def ingest_document(file_path: str) -> dict:
    """Load, chunk, and embed a document into the vector store."""
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext == ".pdf":
        loader = PyPDFLoader(file_path)
    elif ext in (".docx", ".doc"):
        loader = Docx2txtLoader(file_path)
    elif ext in (".txt", ".md", ".java", ".py", ".yml", ".yaml", ".json", ".xml"):
        loader = TextFileLoader(file_path)
    else:
        return {"status": "error", "message": f"Unsupported file type: {ext}"}

    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    chunks = splitter.split_documents(docs)

    # tag each chunk with source filename
    for c in chunks:
        c.metadata["source_file"] = path.name

    vs = get_vectorstore()
    vs.add_documents(chunks)
    vs.persist()

    return {"status": "ok", "chunks_ingested": len(chunks), "file": path.name}

def search_docs(query: str, k: int = 6) -> str:
    """Search the reference document store."""
    vs = get_vectorstore()
    results = vs.similarity_search(query, k=k)
    if not results:
        return "No relevant context found in uploaded documents."
    parts = []
    for i, r in enumerate(results, 1):
        src = r.metadata.get("source_file", "unknown")
        parts.append(f"[Doc {i} — {src}]\n{r.page_content}")
    return "\n\n".join(parts)

# ─── LangChain Tools ─────────────────────────────────────────────────────────

@tool
def search_reference_docs(query: str) -> str:
    """
    Search the JPMC / project reference documents that have been uploaded.
    Use this FIRST before generating any code to understand requirements,
    architecture, data models, APIs, and business logic described in the docs.
    """
    return search_docs(query)