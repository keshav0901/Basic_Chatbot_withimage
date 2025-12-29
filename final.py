# import os
# from PIL import Image, ImageOps, ImageEnhance
# import pytesseract
# from langchain_community.document_loaders import PyPDFLoader, TextLoader, UnstructuredPDFLoader
# from langchain_text_splitters import RecursiveCharacterTextSplitter
# from langchain_ollama import ChatOllama, OllamaEmbeddings
# from langchain_community.vectorstores import FAISS
# from langchain_core.documents import Document
# from langchain_core.messages import HumanMessage, AIMessage
# from langchain_community.chat_message_histories import ChatMessageHistory

# # ----------------------------
# # Configuration
# # ----------------------------
# EMBEDDING_MODEL = "nomic-embed-text"
# LLM_MODEL = "llama3.1:8b"
# VISION_MODEL = "llava:7b"
# CHUNK_SIZE = 1000
# CHUNK_OVERLAP = 200
# RETRIEVE_K = 5

# # ----------------------------
# # Globals
# # ----------------------------
# chat_history = ChatMessageHistory()
# vectorstore = None


# # ----------------------------
# # Document Loading + OCR + Vision Integration
# # ----------------------------
# def index_selected_files(file_list):
#     print("\n📂 Indexing selected documents...\n")

#     documents = []
#     for file in file_list:
#         if not os.path.exists(file):
#             print(f"❌ File not found: {file}")
#             continue

#         try:
#             # ---------------- PDF ----------------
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

#             # ---------------- IMAGE ----------------
#             elif file.lower().endswith((".png", ".jpg", ".jpeg")):
#                 print(f"🖼️ Processing image: {os.path.basename(file)}")
#                 text = ""

#                 # 🔹 Try Ollama Vision (LLaVA)
#                 try:
#                     print("🔍 Using Ollama Vision model (llava:7b)...")
#                     vision_llm = ChatOllama(model=VISION_MODEL, temperature=0.1)
#                     response = vision_llm.invoke({
#                         "images": [file],
#                         "input": "Extract and clearly write all readable text, labels, and visible text from this image."
#                     })
#                     text = response.strip()
#                     if len(text) > 0:
#                         print(f"✅ LLaVA extracted {len(text.split())} words.")
#                     else:
#                         raise Exception("Empty response from LLaVA.")
#                 except Exception as e:
#                     print(f"⚠️ Vision model failed ({e}), trying EasyOCR...")
#                     try:
#                         import easyocr
#                         reader = easyocr.Reader(['en'])
#                         result = reader.readtext(file, detail=0)
#                         text = "\n".join(result)
#                         print(f"✅ EasyOCR extracted {len(text.split())} words.")
#                     except Exception as e2:
#                         print(f"⚠️ EasyOCR failed ({e2}), using pytesseract...")
#                         img = Image.open(file).convert("L")
#                         img = ImageOps.autocontrast(img)
#                         img = ImageEnhance.Contrast(img).enhance(2)
#                         text = pytesseract.image_to_string(img, config="--oem 3 --psm 6")
#                         print(f"✅ pytesseract extracted {len(text.split())} words.")

#                 documents.append(Document(page_content=text, metadata={"source": file}))

#             # ---------------- TEXT ----------------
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
# # Query Reformulation (History Aware)
# # ----------------------------
# def get_contextual_query(llm, chat_history, user_input):
#     if not chat_history:
#         return user_input
#     context = "\n".join(
#         [f"User: {m.content}" if isinstance(m, HumanMessage) else f"AI: {m.content}" for m in chat_history]
#     )
#     prompt = f"""
# Reformulate this question to be self-contained, considering prior context:
# Chat history:
# {context}

# Original question: {user_input}
# """
#     try:
#         response = llm.invoke(prompt)
#         return response.strip()
#     except Exception:
#         return user_input


# # ----------------------------
# # Core RAG Pipeline
# # ----------------------------
# # def run_rag(llm, retriever, chat_history, user_input):
# #     query = get_contextual_query(llm, chat_history, user_input)
# #     docs = retriever.get_relevant_documents(query)

# #     if not docs:
# #         return "I couldn’t find relevant information in the uploaded documents."

# #     context = "\n\n".join([d.page_content for d in docs])
# #     print("\n📘 Retrieved Context Preview:\n", context[:500], "...\n")

# #     prompt = f"""
# # You are a helpful and knowledgeable assistant.
# # Use the context below to answer the question.
# # If the answer is not found, say:
# # "I don’t have that information in the uploaded documents."

# # Context:
# # {context}

# # Question: {user_input}
# # """
# #     response = llm.invoke(prompt)
# #     return response.strip()

# def run_rag(llm, retriever, chat_history, user_input):
#     query = get_contextual_query(llm, chat_history, user_input)
#     docs = retriever.invoke(query)  # ✅ Compatible with latest LangChain

#     if not docs:
#         return "I couldn’t find relevant information in the uploaded documents."

#     context = "\n\n".join([d.page_content for d in docs])
#     print("\n📘 Retrieved Context Preview:\n", context[:500], "...\n")

#     # 🔹 Better structured and contextual prompt
#     prompt = f"""
# You are an expert AI assistant that explains academic and technical content clearly.
# Use the provided context to answer the question in a structured, ChatGPT-style format.

# Guidelines:
# - Start with a concise summary.
# - Use clear section headings (### Heading)
# - Use bullet points where appropriate.
# - Maintain academic clarity.
# - If the answer is not in the context, say: "I don’t have that information in the uploaded documents."

# ---
# Context:
# {context}

# ---
# Question: {user_input}

# Now write a well-structured, clearly formatted answer.
# """

#     response = llm.invoke(prompt)

#     # ✅ Extract content safely
#     if hasattr(response, "content"):
#         answer_text = response.content
#     else:
#         answer_text = str(response)

#     # ✅ Post-process for readability
#     clean_response = (
#         answer_text.strip()
#         .replace("•", "-")
#         .replace("**", "")
#         .replace("###", "\n\n###")  # Add spacing for terminal readability
#     )

#     return clean_response



# # ----------------------------
# # Chat Loop
# # ----------------------------
# def chat_loop(vectorstore):
#     print("\n🤖 Offline RAG Chatbot Ready!")
#     print("Type '/exit' to quit.\n")

#     llm = ChatOllama(model=LLM_MODEL, temperature=0.7)
#     retriever = vectorstore.as_retriever(search_kwargs={"k": RETRIEVE_K})

#     while True:
#         user_input = input("You: ").strip()
#         if user_input.lower() in ["/exit", "quit", "q"]:
#             print("👋 Goodbye!")
#             break

#         result = run_rag(llm, retriever, chat_history.messages, user_input)

#         print("\nBot:\n" + "-" * 50)
#         print(result)
#         print("-" * 50 + "\n")

#         chat_history.add_message(HumanMessage(content=user_input))
#         chat_history.add_message(AIMessage(content=result))

#         # Limit to last 20 messages
#         if len(chat_history.messages) > 20:
#             chat_history.messages = chat_history.messages[-20:]


# # ----------------------------
# # Run Script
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







import os
import sys
from pathlib import Path
from typing import List

# PDF -> images
from pdf2image import convert_from_path
from PIL import Image

# TrOCR
from transformers import TrOCRProcessor, VisionEncoderDecoderModel
import torch

# Text Splitting
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Embedding + Vector Store (FAISS)
from langchain.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

# Utilities
import argparse
import tqdm

# ---------------- CONFIG ----------------
PDF_PATH = "data/basic_chatbot/data/Updated Machine Learning IEM 08-09-2021.pdf"
OUTPUT_DIR = "ocr_output"
TROCR_MODEL = "microsoft/trocr-large-printed"    # or handwritten model
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
TOP_K = 3  # Number of best chunks to return (offline answer = top results)
# ----------------------------------------

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------------- OCR FUNCTIONS ----------------
def pdf_to_images(pdf_path: str, dpi: int = 300) -> List[str]:
    print(f"[+] Converting PDF -> images: {pdf_path}")
    images = convert_from_path(pdf_path, dpi=dpi)
    saved = []
    for i, img in enumerate(images):
        img_path = Path(OUTPUT_DIR) / f"page_{i:04d}.jpg"
        img.save(str(img_path), "JPEG")
        saved.append(str(img_path))
    print(f"[+] Saved {len(saved)} images to {OUTPUT_DIR}")
    return saved

def load_trocr():
    print("[+] Loading TrOCR model...")
    processor = TrOCRProcessor.from_pretrained(TROCR_MODEL)
    model = VisionEncoderDecoderModel.from_pretrained(TROCR_MODEL).to(DEVICE)
    model.eval()
    return processor, model

@torch.no_grad()
def ocr_image(image_path: str, processor, model) -> str:
    img = Image.open(image_path).convert("RGB")
    pixel_values = processor(images=img, return_tensors="pt").pixel_values.to(DEVICE)
    generated_ids = model.generate(pixel_values, max_length=512)
    text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
    return text

def ocr_all_images(image_paths: List[str], processor, model) -> str:
    extracted_text = []
    for img in tqdm.tqdm(image_paths, desc="OCR pages"):
        try:
            txt = ocr_image(img, processor, model)
        except:
            txt = ""
        extracted_text.append(f"\n\n=== {os.path.basename(img)} ===\n{txt}")
    return "\n".join(extracted_text)

# ---------------- TEXT → CHUNKS → FAISS ----------------
def text_to_chunks(text: str):
    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    chunks = splitter.split_text(text)
    print(f"[+] Split into {len(chunks)} chunks")
    return chunks

def build_vectorstore(chunks: List[str]):
    emb = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    db = FAISS.from_texts(chunks, emb)
    db.save_local(OUTPUT_DIR + "/faiss_index")
    print("[+] FAISS Index Saved")
    return db

def load_vectorstore():
    emb = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    db = FAISS.load_local(OUTPUT_DIR + "/faiss_index", emb)
    print("[+] FAISS Index Loaded")
    return db

# ---------------- ❗OFFLINE QUERY SYSTEM ----------------
def offline_query(db, query: str):
    """No LLM, just return top-k similar chunks"""
    docs = db.similarity_search(query, k=TOP_K)
    res = "\n\n".join([f"--- Match {i+1} ---\n{d.page_content}" for i, d in enumerate(docs)])
    return res


# ---------------- MAIN ----------------
def main(pdf_path: str, rebuild_index=True):
    images = pdf_to_images(pdf_path)

    processor, model = load_trocr()
    text = ocr_all_images(images, processor, model)

    text_file = Path(OUTPUT_DIR) / "ocr_text.txt"
    text_file.write_text(text, encoding="utf-8")
    print(f"[+] OCR text saved to {text_file}")

    chunks = text_to_chunks(text)

    if rebuild_index:
        db = build_vectorstore(chunks)
    else:
        db = load_vectorstore()

    print("\n====== OFFLINE RAG READY ======")
    while True:
        q = input("\n🔍 Query (type 'exit'): ").strip()
        if q.lower() == "exit":
            break
        answer = offline_query(db, q)
        print("\n🧠 OFFLINE ANSWER (TOP MATCHES):")
        print(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", type=str, default=PDF_PATH)
    parser.add_argument("--no-rebuild", action="store_true")
    args = parser.parse_args()

    main(args.pdf, rebuild_index=not args.no_rebuild)
