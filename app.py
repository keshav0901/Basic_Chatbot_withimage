# # #!/usr/bin/env python3
# # """
# # Offline CLI RAG Chatbot (User-selected Docs + FAISS + Ollama + Memory)
# # """

# # # import os
# # # from langchain_community.document_loaders import PyPDFLoader, TextLoader
# # # from langchain_text_splitters import RecursiveCharacterTextSplitter
# # # from langchain_ollama import ChatOllama, OllamaEmbeddings
# # # from langchain_community.vectorstores import FAISS
# # # from langchain_core.messages import HumanMessage, AIMessage
# # # from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
# # # from langchain_core.runnables import RunnablePassthrough
# # # from langchain_core.output_parsers import StrOutputParser
# # # from langchain_community.document_loaders import PyPDFLoader, TextLoader, UnstructuredPDFLoader
# # # import pytesseract
# # # from PIL import Image
# # # import pytesseract
# # # from langchain.schema import Document


# # # import os
# # # from PIL import Image
# # # import pytesseract
# # # from langchain_community.document_loaders import PyPDFLoader, TextLoader, UnstructuredPDFLoader
# # # from langchain_text_splitters import RecursiveCharacterTextSplitter
# # # from langchain_ollama import ChatOllama, OllamaEmbeddings
# # # from langchain_community.vectorstores import FAISS
# # # from langchain_core.documents import Document   # ✅ fixed import
# # # from langchain_core.messages import HumanMessage, AIMessage
# # # from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
# # # from langchain_core.runnables import RunnablePassthrough
# # # from langchain_core.output_parsers import StrOutputParser

# # # # ----------------------------
# # # # Configuration
# # # # ----------------------------
# # # EMBEDDING_MODEL = "nomic-embed-text"
# # # LLM_MODEL = "llama3.1:8b"   # Make sure this model is installed in Ollama
# # # CHUNK_SIZE = 1000
# # # CHUNK_OVERLAP = 200
# # # RETRIEVE_K = 4

# # # # ----------------------------
# # # # Globals
# # # # ----------------------------
# # # chat_history = []
# # # vectorstore = None


# # # # ----------------------------
# # # # Document Loading + Indexing
# # # # ----------------------------
# # # # def index_selected_files(file_list):
# # # #     """Load user-selected PDFs/TXTs, split, embed, and build FAISS index."""
# # # #     print("\n📂 Indexing selected documents...\n")

# # # #     documents = []
# # # #     for file in file_list:
# # # #         if not os.path.exists(file):
# # # #             print(f"❌ File not found: {file}")
# # # #             continue

# # # #         try:
# # # #             if file.lower().endswith(".pdf"):
# # # #                 loader = PyPDFLoader(file)
# # # #                 docs = loader.load()
# # # #                 print(f"✅ Loaded PDF: {os.path.basename(file)} ({len(docs)} pages)")
# # # #                 documents.extend(docs)
# # # #             elif file.lower().endswith(".txt"):
# # # #                 loader = TextLoader(file, encoding="utf-8")
# # # #                 docs = loader.load()
# # # #                 print(f"✅ Loaded TXT: {os.path.basename(file)}")
# # # #                 documents.extend(docs)
# # # #             else:
# # # #                 print(f"⚠️ Skipped unsupported file: {file}")
# # # #         except Exception as e:
# # # #             print(f"❌ Error loading {file}: {e}")

# # # #     if not documents:
# # # #         print("❌ No valid documents found.")
# # # #         return None

# # # #     print(f"\n🧩 Splitting {len(documents)} documents into chunks...")
# # # #     splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
# # # #     chunks = splitter.split_documents(documents)
# # # #     print(f"✅ Total chunks: {len(chunks)}")

# # # #     print("\n🔢 Generating embeddings and creating FAISS index...")
# # # #     embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
# # # #     vectorstore = FAISS.from_documents(chunks, embeddings)
# # # #     print("✅ Documents indexed successfully!\n")
# # # #     return vectorstore



# # # def index_selected_files(file_list):
# # #     print("\n📂 Indexing selected documents...\n")

# # #     documents = []
# # #     for file in file_list:
# # #         if not os.path.exists(file):
# # #             print(f"❌ File not found: {file}")
# # #             continue

# # #         try:
# # #             if file.lower().endswith(".pdf"):
# # #                 try:
# # #                     loader = PyPDFLoader(file)
# # #                     docs = loader.load()
# # #                     # If empty (scanned PDF), fallback to OCR
# # #                     if all(len(d.page_content.strip()) == 0 for d in docs):
# # #                         print("⚠️ Scanned PDF detected — using OCR mode...")
# # #                         loader = UnstructuredPDFLoader(file, mode="elements")
# # #                         docs = loader.load()
# # #                     print(f"✅ Loaded PDF ({len(docs)} pages)")
# # #                 except Exception as e:
# # #                     print(f"⚠️ PDF parsing failed ({e}), trying OCR...")
# # #                     loader = UnstructuredPDFLoader(file, mode="elements")
# # #                     docs = loader.load()
# # #                 documents.extend(docs)

# # #             elif file.lower().endswith((".png", ".jpg", ".jpeg")):
# # #                 print(f"🖼️ Running OCR on image: {os.path.basename(file)}")
# # #                 text = pytesseract.image_to_string(Image.open(file))
# # #                 documents.append(Document(page_content=text, metadata={"source": file}))
# # #                 print(f"✅ Extracted {len(text.split())} words from image.")

# # #             elif file.lower().endswith(".txt"):
# # #                 loader = TextLoader(file, encoding="utf-8")
# # #                 docs = loader.load()
# # #                 print(f"✅ Loaded TXT: {os.path.basename(file)}")
# # #                 documents.extend(docs)

# # #             else:
# # #                 print(f"⚠️ Unsupported file: {file}")

# # #         except Exception as e:
# # #             print(f"❌ Error loading {file}: {e}")

# # #     if not documents:
# # #         print("❌ No valid documents found.")
# # #         return None

# # #     print(f"\n🧩 Splitting {len(documents)} documents into chunks...")
# # #     splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
# # #     chunks = splitter.split_documents(documents)
# # #     print(f"✅ Total chunks: {len(chunks)}")

# # #     print("\n🔢 Generating embeddings and creating FAISS index...")
# # #     embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
# # #     vectorstore = FAISS.from_documents(chunks, embeddings)
# # #     print("✅ Documents indexed successfully!\n")
# # #     return vectorstore


# # # # ----------------------------
# # # # Build RAG Chain
# # # # ----------------------------
# # # def build_rag_chain(vectorstore):
# # #     """Build a RAG pipeline with memory and detailed response style."""
# # #     llm = ChatOllama(model=LLM_MODEL, temperature=0.7)
# # #     retriever = vectorstore.as_retriever(search_kwargs={"k": RETRIEVE_K})

# # #     # Reformulate question based on chat history
# # #     contextualize_q_prompt = ChatPromptTemplate.from_messages([
# # #         ("system",
# # #          "Given the chat history and the latest user question, reformulate it into a standalone question "
# # #          "that can be understood without the chat history. Do NOT answer, just reformulate."),
# # #         MessagesPlaceholder("chat_history"),
# # #         ("human", "{input}"),
# # #     ])

# # #     history_aware_retriever = (
# # #         contextualize_q_prompt
# # #         | llm
# # #         | StrOutputParser()
# # #         | retriever
# # #     )

# # #     # Detailed QA prompt
# # #     qa_prompt = ChatPromptTemplate.from_messages([
# # #     ("system",
# # #      "You are a helpful assistant. Answer using ONLY the uploaded documents. "
# # #      "If the answer is not in the documents, say 'I don't have that information in the uploaded documents.' "
# # #      "Your answers must be detailed, well-organized, and natural — not bullet-pointed or document-indexed. "
# # #      "When summarizing, provide a coherent paragraph-level summary instead of listing pages or document numbers. "
# # #      "Include context, main ideas, and key takeaways in flowing English text.\n\n"
# # #      "Context:\n{context}"),
# # #     MessagesPlaceholder("chat_history"),
# # #     ("human", "{input}"),
# # # ])

# # #     rag_chain = (
# # #         RunnablePassthrough.assign(context=history_aware_retriever)
# # #         | qa_prompt
# # #         | llm
# # #         | StrOutputParser()
# # #     )
# # #     return rag_chain


# # # # ----------------------------
# # # # Chat Loop
# # # # ----------------------------
# # # def chat_loop():
# # #     print("\n🤖 Offline RAG Chatbot is ready!")
# # #     print("Type '/exit' to quit.\n")

# # #     rag_chain = build_rag_chain(vectorstore)

# # #     while True:
# # #         user_input = input("You: ").strip()
# # #         if user_input.lower() in ["/exit", "quit", "q"]:
# # #             print("👋 Goodbye!")
# # #             break

# # #         result = rag_chain.invoke({
# # #             "input": user_input,
# # #             "chat_history": chat_history
# # #         })

# # #         print("\nBot:\n" + "-" * 50)
# # #         print(result)
# # #         print("-" * 50 + "\n")

# # #         chat_history.append(HumanMessage(content=user_input))
# # #         chat_history.append(AIMessage(content=result))

# # #         # Keep last 20 messages only
# # #         if len(chat_history) > 20:
# # #             del chat_history[:-20]


# # # # ----------------------------
# # # # Run
# # # # ----------------------------
# # # if __name__ == "__main__":
# # #     print("\n=== Offline CLI RAG Chatbot ===")
# # #     print("Example: data/report.pdf, notes.txt, summary.pdf\n")

# # #     user_input = input("Enter file paths (comma separated): ").strip()
# # #     if not user_input:
# # #         print("❌ No files entered. Exiting.")
# # #         exit()

# # #     files = [f.strip() for f in user_input.split(",") if f.strip()]
# # #     vectorstore = index_selected_files(files)

# # #     if vectorstore:
# # #         chat_loop()
# # #     else:
# # #         print("❌ No valid files to index.")











# #########mosttttttttttttttt porfectttttttttt codeeeeeeeeeeeeeeee

# import os
# from PIL import Image, ImageOps, ImageEnhance
# import pytesseract
# from langchain_community.document_loaders import PyPDFLoader, TextLoader, UnstructuredPDFLoader
# from langchain_text_splitters import RecursiveCharacterTextSplitter
# from langchain_ollama import ChatOllama, OllamaEmbeddings
# from langchain_community.vectorstores import FAISS
# from langchain_core.documents import Document
# from langchain_core.messages import HumanMessage, AIMessage
# from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain_core.runnables import RunnablePassthrough
# from langchain_core.output_parsers import StrOutputParser
# from langchain_community.chat_message_histories import ChatMessageHistory  # ✅ replacement for memory

# # ----------------------------
# # Configuration
# # ----------------------------
# EMBEDDING_MODEL = "nomic-embed-text"
# LLM_MODEL = "llama3.1:8b"
# CHUNK_SIZE = 1000
# CHUNK_OVERLAP = 200
# RETRIEVE_K = 5

# # ----------------------------
# # Globals
# # ----------------------------
# chat_history = ChatMessageHistory()
# vectorstore = None


# # ----------------------------
# # Document Loading + OCR Integration
# # ----------------------------
# def index_selected_files(file_list):
#     print("\n📂 Indexing selected documents...\n")

#     documents = []
#     for file in file_list:
#         if not os.path.exists(file):
#             print(f"❌ File not found: {file}")
#             continue

#         try:
#             if file.lower().endswith(".pdf"):
#                 try:
#                     loader = PyPDFLoader(file)
#                     docs = loader.load()
#                     if all(len(d.page_content.strip()) == 0 for d in docs):
#                         print("⚠️ Scanned PDF detected — using OCR mode...")
#                         loader = UnstructuredPDFLoader(file, mode="elements")
#                         docs = loader.load()
#                     print(f"✅ Loaded PDF: {os.path.basename(file)} ({len(docs)} pages)")
#                 except Exception as e:
#                     print(f"⚠️ PDF parsing failed ({e}), using OCR fallback...")
#                     loader = UnstructuredPDFLoader(file, mode="elements")
#                     docs = loader.load()
#                 documents.extend(docs)

#             elif file.lower().endswith((".png", ".jpg", ".jpeg")):
#                 print(f"🖼️ Running OCR on image: {os.path.basename(file)}")
#                 img = Image.open(file).convert("L")
#                 img = ImageOps.autocontrast(img)
#                 img = ImageEnhance.Contrast(img).enhance(2)
#                 text = pytesseract.image_to_string(img, config="--oem 3 --psm 6")

#                 print(f"🧾 OCR Text from {file}:\n{text[:500]}\n")
#                 documents.append(Document(page_content=text, metadata={"source": file}))
#                 print(f"✅ Extracted {len(text.split())} words from image.")

#             elif file.lower().endswith(".txt"):
#                 loader = TextLoader(file, encoding="utf-8")
#                 docs = loader.load()
#                 print(f"✅ Loaded TXT: {os.path.basename(file)}")
#                 documents.extend(docs)

#             else:
#                 print(f"⚠️ Unsupported file type: {file}")

#         except Exception as e:
#             print(f"❌ Error loading {file}: {e}")

#     if not documents:
#         print("❌ No valid documents found.")
#         return None

#     print(f"\n🧩 Splitting {len(documents)} documents into chunks...")
#     splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
#     chunks = splitter.split_documents(documents)
#     print(f"✅ Total chunks: {len(chunks)}")

#     print("\n🔢 Generating embeddings and creating FAISS index...")
#     embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
#     vectorstore = FAISS.from_documents(chunks, embeddings)
#     print("✅ Documents indexed successfully!\n")
#     return vectorstore


# # ----------------------------
# # Build RAG Chain
# # ----------------------------
# def build_rag_chain(vectorstore):
#     llm = ChatOllama(model=LLM_MODEL, temperature=0.7)
#     retriever = vectorstore.as_retriever(search_kwargs={"k": RETRIEVE_K})

#     # Reformulate question using chat history context
#     contextualize_q_prompt = ChatPromptTemplate.from_messages([
#         ("system", "Given the chat history and user query, reformulate it into a self-contained question."),
#         MessagesPlaceholder("chat_history"),
#         ("human", "{input}")
#     ])

#     history_aware_retriever = (
#         contextualize_q_prompt
#         | llm
#         | StrOutputParser()
#         | retriever
#     )

#     qa_prompt = ChatPromptTemplate.from_messages([
#         ("system",
#          "You are a highly knowledgeable AI assistant. "
#          "Answer strictly based on the uploaded documents. "
#          "If the answer is not in the documents, respond with "
#          "'I don’t have that information in the uploaded documents.' "
#          "Your responses must be detailed, natural, and paragraph-style. "
#          "Do not list filenames or page numbers.\n\nContext:\n{context}"),
#         MessagesPlaceholder("chat_history"),
#         ("human", "{input}")
#     ])

#     rag_chain = (
#         RunnablePassthrough.assign(context=history_aware_retriever)
#         | qa_prompt
#         | llm
#         | StrOutputParser()
#     )
#     return rag_chain


# # ----------------------------
# # Chat Loop
# # ----------------------------
# def chat_loop(vectorstore):
#     print("\n🤖 Offline RAG Chatbot is ready!")
#     print("Type '/exit' to quit.\n")

#     rag_chain = build_rag_chain(vectorstore)

#     while True:
#         user_input = input("You: ").strip()
#         if user_input.lower() in ["/exit", "quit", "q"]:
#             print("👋 Goodbye!")
#             break

#         result = rag_chain.invoke({
#             "input": user_input,
#             "chat_history": chat_history.messages
#         })

#         print("\nBot:\n" + "-" * 50)
#         print(result)
#         print("-" * 50 + "\n")

#         chat_history.add_message(HumanMessage(content=user_input))
#         chat_history.add_message(AIMessage(content=result))

#         # Keep last 20 messages
#         if len(chat_history.messages) > 20:
#             chat_history.messages = chat_history.messages[-20:]


# # ----------------------------
# # Run
# # ----------------------------
# if __name__ == "__main__":
#     print("\n=== Offline CLI RAG Chatbot ===")
#     print("Example: data/report.pdf, notes.txt, diagram.png\n")

#     user_input = input("Enter file paths (comma separated): ").strip()
#     if not user_input:
#         print("❌ No files entered. Exiting.")
#         exit()

#     files = [f.strip() for f in user_input.split(",") if f.strip()]
#     vectorstore = index_selected_files(files)

#     if vectorstore:
#         chat_loop(vectorstore)
#     else:
#         print("❌ No valid files to index.")


# # import os
# # from PIL import Image, ImageOps, ImageEnhance
# # import pytesseract
# # from langchain_community.document_loaders import PyPDFLoader, TextLoader, UnstructuredPDFLoader
# # from langchain_text_splitters import RecursiveCharacterTextSplitter
# # from langchain_ollama import ChatOllama, OllamaEmbeddings
# # from langchain_community.vectorstores import FAISS
# # from langchain_core.documents import Document
# # from langchain_core.messages import HumanMessage, AIMessage
# # from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
# # from langchain_core.runnables import RunnablePassthrough, RunnableLambda
# # from langchain_core.output_parsers import StrOutputParser
# # from langchain_community.chat_message_histories import ChatMessageHistory

# # # ----------------------------
# # # Configuration
# # # ----------------------------
# # EMBEDDING_MODEL = "nomic-embed-text"
# # LLM_MODEL = "llama3.1:8b"
# # CHUNK_SIZE = 1000
# # CHUNK_OVERLAP = 200
# # RETRIEVE_K = 5

# # # ----------------------------
# # # Globals
# # # ----------------------------
# # chat_history = ChatMessageHistory()
# # vectorstore = None

# # # ----------------------------
# # # Document Loading + OCR Integration
# # # ----------------------------
# # def index_selected_files(file_list):
# #     print("\n📂 Indexing selected documents...\n")

# #     documents = []
# #     for file in file_list:
# #         if not os.path.exists(file):
# #             print(f"❌ File not found: {file}")
# #             continue

# #         try:
# #             if file.lower().endswith(".pdf"):
# #                 try:
# #                     loader = PyPDFLoader(file)
# #                     docs = loader.load()
# #                     if all(len(d.page_content.strip()) == 0 for d in docs):
# #                         print("⚠️ Scanned PDF detected — using OCR mode...")
# #                         loader = UnstructuredPDFLoader(file, mode="elements")
# #                         docs = loader.load()
# #                     print(f"✅ Loaded PDF: {os.path.basename(file)} ({len(docs)} pages)")
# #                 except Exception as e:
# #                     print(f"⚠️ PDF parsing failed ({e}), using OCR fallback...")
# #                     loader = UnstructuredPDFLoader(file, mode="elements")
# #                     docs = loader.load()
# #                 documents.extend(docs)

# #             elif file.lower().endswith((".png", ".jpg", ".jpeg")):
# #                 print(f"🖼️ Running OCR on image: {os.path.basename(file)}")
# #                 img = Image.open(file)
# #                 img = ImageOps.grayscale(img)
# #                 img = ImageOps.autocontrast(img)
# #                 img = ImageEnhance.Contrast(img).enhance(2)
# #                 text = pytesseract.image_to_string(img, lang="eng", config="--oem 3 --psm 4")
# #                 print(f"🧾 OCR Text from {file}:\n{text[:400]}\n")
# #                 documents.append(Document(page_content=text, metadata={"source": file}))
# #                 print(f"✅ Extracted {len(text.split())} words from image.")

# #             elif file.lower().endswith(".txt"):
# #                 loader = TextLoader(file, encoding="utf-8")
# #                 docs = loader.load()
# #                 print(f"✅ Loaded TXT: {os.path.basename(file)}")
# #                 documents.extend(docs)

# #             else:
# #                 print(f"⚠️ Unsupported file type: {file}")

# #         except Exception as e:
# #             print(f"❌ Error loading {file}: {e}")

# #     if not documents:
# #         print("❌ No valid documents found.")
# #         return None

# #     print(f"\n🧩 Splitting {len(documents)} documents into chunks...")
# #     splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
# #     chunks = splitter.split_documents(documents)
# #     print(f"✅ Total chunks: {len(chunks)}")

# #     print("\n🔢 Generating embeddings and creating FAISS index...")
# #     embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
# #     vectorstore = FAISS.from_documents(chunks, embeddings)
# #     print("✅ Documents indexed successfully!\n")
# #     return vectorstore


# # # ----------------------------
# # # Build RAG Chain (Improved)
# # # ----------------------------
# # def build_rag_chain(vectorstore):
# #     llm = ChatOllama(model=LLM_MODEL, temperature=0.7)
# #     retriever = vectorstore.as_retriever(search_kwargs={"k": RETRIEVE_K})

# #     # Reformulate query using chat history
# #     contextualize_q_prompt = ChatPromptTemplate.from_messages([
# #         ("system", "You are a query reformulation AI. Rewrite the user question into a self-contained version using chat history."),
# #         MessagesPlaceholder("chat_history"),
# #         ("human", "{input}")
# #     ])

# #     def reformulate(inputs):
# #         messages = contextualize_q_prompt.format_messages(**inputs)
# #         reformulated_q = llm.invoke(messages)
# #         return {"reformulated_q": reformulated_q.content, **inputs}

# #     def retrieve_context(inputs):
# #         docs = retriever.invoke(inputs["reformulated_q"])
# #         context_text = "\n\n".join([d.page_content for d in docs])
# #         if not context_text.strip():
# #             context_text = "No relevant context found."
# #         return {"context": context_text, **inputs}

# #     qa_prompt = ChatPromptTemplate.from_messages([
# #         ("system",
# #          "You are a knowledgeable AI assistant. "
# #          "Answer only using the information provided in the context below. "
# #          "If the context does not contain the answer, reply with: "
# #          "'I don’t have that information in the uploaded documents.' "
# #          "Use natural, paragraph-style explanations.\n\n"
# #          "Context:\n{context}"),
# #         MessagesPlaceholder("chat_history"),
# #         ("human", "{input}")
# #     ])

# #     rag_chain = (
# #         RunnableLambda(reformulate)
# #         | RunnableLambda(retrieve_context)
# #         | qa_prompt
# #         | llm
# #         | StrOutputParser()
# #     )

# #     return rag_chain


# # # ----------------------------
# # # Chat Loop
# # # ----------------------------
# # def chat_loop(vectorstore):
# #     print("\n🤖 Offline RAG Chatbot is ready!")
# #     print("Type '/exit' to quit.\n")

# #     rag_chain = build_rag_chain(vectorstore)

# #     while True:
# #         user_input = input("You: ").strip()
# #         if user_input.lower() in ["/exit", "quit", "q"]:
# #             print("👋 Goodbye!")
# #             break

# #         # Run RAG chain
# #         result = rag_chain.invoke({
# #             "input": user_input,
# #             "chat_history": chat_history.messages
# #         })

# #         print("\nBot:\n" + "-" * 50)
# #         print(result)
# #         print("-" * 50 + "\n")

# #         # Update history
# #         chat_history.add_message(HumanMessage(content=user_input))
# #         chat_history.add_message(AIMessage(content=result))

# #         # Keep last 15 messages
# #         if len(chat_history.messages) > 15:
# #             chat_history.messages = chat_history.messages[-15:]


# # # ----------------------------
# # # Run
# # # ----------------------------
# # if __name__ == "__main__":
# #     print("\n=== Offline CLI RAG Chatbot ===")
# #     print("Example: data/report.pdf, notes.txt, diagram.png\n")

# #     user_input = input("Enter file paths (comma separated): ").strip()
# #     if not user_input:
# #         print("❌ No files entered. Exiting.")
# #         exit()

# #     files = [f.strip() for f in user_input.split(",") if f.strip()]
# #     vectorstore = index_selected_files(files)

# #     if vectorstore:
# #         chat_loop(vectorstore)
# #     else:
# #         print("❌ No valid files to index.")





import streamlit as st
import os
from pathlib import Path
from pdf2image import convert_from_path

# LangChain / Ollama imports
from langchain_community.document_loaders import PyPDFLoader, TextLoader, UnstructuredPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import OllamaEmbeddings
from langchain_ollama import ChatOllama
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, AIMessage
from langchain_community.chat_message_histories import ChatMessageHistory


# ---------------------------------------
# CONFIG
# ---------------------------------------
TEXT_MODEL = "llama3.1:8b"      # MAIN LLM (detailed answers)
VISION_MODEL = "qwen2.5-vl"      # OCR + image PDF handling
EMBEDDING_MODEL = "nomic-embed-text"

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200
RETRIEVE_K = 5

# Session States
if "vectorstore" not in st.session_state:
    st.session_state.vectorstore = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = ChatMessageHistory()


# ----------------------------------------------------
# IMAGE PDF → OCR USING QWEN2.5-VL
# ----------------------------------------------------
def extract_text_from_image(img_path):
    llm = ChatOllama(model=VISION_MODEL, temperature=0.2)

    prompt = """
Extract all visible text, numbers, labels, arrows, symbols and descriptions from the image.
Return only the extracted text.
"""

    with open(img_path, "rb") as f:
        img_bytes = f.read()

    result = llm.invoke(
        [
            {
                "role": "user",
                "content": prompt,
                "images": [img_bytes]
            }
        ]
    )
    return result.content.strip()


# ----------------------------------------------------
# PDF LOADING (TEXT + IMAGE)
# ----------------------------------------------------
def load_pdf(path: str):
    extracted_docs = []

    try:
        loader = PyPDFLoader(path)
        docs = loader.load()
        if any(len(d.page_content.strip()) > 0 for d in docs):
            return docs
    except:
        pass

    # If no text → OCR approach
    pages = convert_from_path(path)

    for idx, page in enumerate(pages):
        img_path = f"page_{idx}.png"
        page.save(img_path, "PNG")

        extracted = extract_text_from_image(img_path)
        extracted_docs.append(
            Document(
                page_content=extracted,
                metadata={"source": path, "page": idx}
            )
        )
        os.remove(img_path)

    return extracted_docs


# ----------------------------------------------------
# INDEX PDFs → FAISS
# ----------------------------------------------------
def index_pdfs(uploaded_files):
    documents = []

    for uploaded in uploaded_files:
        file_path = f"uploaded_{uploaded.name}"
        with open(file_path, "wb") as f:
            f.write(uploaded.read())

        if uploaded.name.lower().endswith(".pdf"):
            docs = load_pdf(file_path)
            documents.extend(docs)

        elif uploaded.name.lower().endswith(".txt"):
            loader = TextLoader(file_path)
            documents.extend(loader.load())

    if not documents:
        return None

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )

    chunks = splitter.split_documents(documents)

    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
    vectorstore = FAISS.from_documents(chunks, embeddings)

    return vectorstore


# ----------------------------------------------------
# RAG QUERY
# ----------------------------------------------------
def run_rag(llm, retriever, history, user_input):

    docs = retriever.invoke(user_input)
    if not docs:
        return "I could not find relevant information in the uploaded documents."

    context = "\n\n".join(d.page_content for d in docs)

    prompt = f"""
Use the following context to answer the question in detail.
If the answer is missing in the context, say:
"I don't have that information in the uploaded documents."

Context:
{context}

Question:
{user_input}

Provide a clear, step-by-step, and detailed answer.
"""

    response = llm.invoke(prompt)
    return response.content


# ----------------------------------------------------
# STREAMLIT UI
# ----------------------------------------------------
st.title("📄 Offline RAG Chatbot (Llama3.2 8B + Qwen2.5-VL + FAISS)")
st.write("Text + Image PDF Support • Detailed Answers • Fully Offline • GPU Accelerated")

# Upload
uploaded_files = st.file_uploader(
    "Upload PDFs (text/image) or TXT",
    type=["pdf", "txt"],
    accept_multiple_files=True
)

if st.button("📚 Index Documents"):
    with st.spinner("Indexing…"):
        st.session_state.vectorstore = index_pdfs(uploaded_files)

    if st.session_state.vectorstore:
        st.success("Documents indexed successfully!")
    else:
        st.error("Failed to index documents.")


# Chat
st.subheader("💬 Chat with your documents")
user_input = st.text_input("Ask something…")

if st.button("Send") and user_input:
    if not st.session_state.vectorstore:
        st.error("Upload + Index documents first.")
    else:
        llm = ChatOllama(model=TEXT_MODEL, temperature=0.6)   # FIXED for long answers

        retriever = st.session_state.vectorstore.as_retriever(
            search_kwargs={"k": RETRIEVE_K}
        )

        response = run_rag(llm, retriever, st.session_state.chat_history, user_input)

        st.session_state.chat_history.add_message(HumanMessage(content=user_input))
        st.session_state.chat_history.add_message(AIMessage(content=response))

        st.write("### 🤖 Bot:")
        st.write(response)


# History
with st.expander("📝 Chat History"):
    for msg in st.session_state.chat_history.messages:
        if isinstance(msg, HumanMessage):
            st.markdown(f"**You:** {msg.content}")
        else:
            st.markdown(f"**Bot:** {msg.content}")
