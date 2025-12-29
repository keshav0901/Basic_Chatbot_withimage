
# # import os
# # import tempfile
# # from pathlib import Path
# # from PIL import Image, ImageOps, ImageEnhance
# # import pytesseract
# # from pdf2image import convert_from_path

# # # LangChain / Ollama imports (make sure you have the packages installed)
# # from langchain_community.document_loaders import PyPDFLoader, TextLoader, UnstructuredPDFLoader
# # from langchain_text_splitters import RecursiveCharacterTextSplitter
# # from langchain_ollama import ChatOllama, OllamaEmbeddings
# # from langchain_community.vectorstores import FAISS
# # from langchain_core.documents import Document
# # from langchain_core.messages import HumanMessage, AIMessage
# # from langchain_community.chat_message_histories import ChatMessageHistory

# # # ----------------------------
# # # Config
# # # ----------------------------
# # EMBEDDING_MODEL = "nomic-embed-text"
# # LLM_MODEL = "llama3.1:8b"
# # VISION_MODEL = "llava:7b"
# # CHUNK_SIZE = 1000
# # CHUNK_OVERLAP = 200
# # RETRIEVE_K = 5

# # # ----------------------------
# # # Globals
# # # ----------------------------
# # chat_history = ChatMessageHistory()
# # # vectorstore will be returned by index_selected_files
# # # ----------------------------
# # # Utility: extract page images from PDF (uses pdf2image)
# # # ----------------------------
# # def extract_images_from_pdf(pdf_path, dpi=300, out_dir=None):
# #     """
# #     Convert each PDF page into an image file (JPEG) and return list of image paths.
# #     Note: This extracts page images (useful for scanned pages). If you need embedded
# #     images (figures) rather than full pages, consider using PyMuPDF (fitz).
# #     """
# #     if out_dir is None:
# #         out_dir = os.path.join(tempfile.gettempdir(), "pdf_images")
# #     os.makedirs(out_dir, exist_ok=True)
# #     try:
# #         pages = convert_from_path(pdf_path, dpi=dpi)
# #     except Exception as e:
# #         print(f"❌ pdf2image failed for {pdf_path}: {e}")
# #         return []
# #     image_paths = []
# #     for i, page in enumerate(pages):
# #         img_path = os.path.join(out_dir, f"{Path(pdf_path).stem}_page_{i+1}.jpg")
# #         page.save(img_path, "JPEG")
# #         image_paths.append(img_path)
# #     return image_paths

# # # ----------------------------
# # # Vision processing: try LLaVA (Ollama), then EasyOCR, then pytesseract fallback
# # # ----------------------------
# # def extract_text_from_image_with_vision(image_path, vision_model=VISION_MODEL):
# #     """
# #     Attempt to get semantic description + explicit readable text from image using vision LLM.
# #     Returns a dict with keys: text, explanation (both strings).
# #     """
# #     # 1) Try LLaVA via ChatOllama
# #     try:
# #         print("🔍 Trying vision LLM (LLaVA)...")
# #         vision_llm = ChatOllama(model=vision_model, temperature=0.0)
# #         # The invocation shape below matches earlier style — adapt if your ChatOllama wrapper differs
# #         response = vision_llm.invoke({
# #             "images": [image_path],
# #             "input": (
# #                 "You are given an image. Return structured output with:\n"
# #                 "1) 'explanation' -> a concise description of the visual content, labels, diagrams, structure.\n"
# #                 "2) 'text' -> all readable text found in the image (in plain lines), if any.\n\n"
# #                 "Return as plain text, first the explanation, then a separator '---TEXT---', then the readable text."
# #             )
# #         })
# #         # response may be a string or an object with .content
# #         raw = response.content if hasattr(response, "content") else str(response)
# #         if raw and raw.strip():
# #             if '---TEXT---' in raw:
# #                 explanation, text = raw.split('---TEXT---', 1)
# #             else:
# #                 explanation, text = raw, ""
# #             return {"explanation": explanation.strip(), "text": text.strip()}
# #         else:
# #             raise Exception("Empty response from LLaVA")
# #     except Exception as e:
# #         print(f"⚠️ Vision LLM failed: {e}")

# #     # 2) Try EasyOCR
# #     try:
# #         print("🔍 Trying EasyOCR fallback...")
# #         import easyocr
# #         reader = easyocr.Reader(['en'])
# #         res = reader.readtext(image_path, detail=0)
# #         text = "\n".join(res)
# #         return {"explanation": "", "text": text}
# #     except Exception as e:
# #         print(f"⚠️ EasyOCR failed: {e}")

# #     # 3) pytesseract fallback
# #     try:
# #         print("🔍 Trying pytesseract fallback...")
# #         img = Image.open(image_path).convert("L")
# #         img = ImageOps.autocontrast(img)
# #         img = ImageEnhance.Contrast(img).enhance(2)
# #         text = pytesseract.image_to_string(img, config="--oem 3 --psm 6")
# #         return {"explanation": "", "text": text}
# #     except Exception as e:
# #         print(f"❌ All OCR/vision fallbacks failed: {e}")
# #         return {"explanation": "", "text": ""}

# # # ----------------------------
# # # Indexing: load PDFs / images / text and create FAISS vectorstore
# # # ----------------------------
# # def index_selected_files(file_list):
# #     """
# #     Load each file, extract text and images (for PDFs extract page images),
# #     create Document objects (text docs and image-docs where image-doc.page_content
# #     is a vision-derived description + OCR text), then embed and index with FAISS.
# #     """
# #     print("\n📂 Indexing selected documents...\n")
# #     documents = []

# #     for file in file_list:
# #         if not os.path.exists(file):
# #             print(f"❌ File not found: {file}")
# #             continue

# #         file_lower = file.lower()
# #         try:
# #             # ---------------- PDF ----------------
# #             if file_lower.endswith(".pdf"):
# #                 print(f"📄 Loading PDF: {os.path.basename(file)}")
# #                 try:
# #                     loader = PyPDFLoader(file)
# #                     docs = loader.load()
# #                     # If pages are blank (scanned) try unstructured loader
# #                     if all(len(d.page_content.strip()) == 0 for d in docs):
# #                         print("⚠️ PDF pages appear empty — using UnstructuredPDFLoader (elements) fallback.")
# #                         loader = UnstructuredPDFLoader(file, mode="elements")
# #                         docs = loader.load()
# #                 except Exception as e:
# #                     print(f"⚠️ PDF parsing failed ({e}) — using UnstructuredPDFLoader fallback.")
# #                     loader = UnstructuredPDFLoader(file, mode="elements")
# #                     docs = loader.load()
# #                 # Add textual page docs
# #                 for d in docs:
# #                     # attach source metadata with page info if available
# #                     src = d.metadata.get("source", file)
# #                     documents.append(Document(page_content=d.page_content, metadata={"source": src}))

# #                 # Extract page images (useful for scanned diagrams). Save images to temp dir.
# #                 image_paths = extract_images_from_pdf(file)
# #                 if image_paths:
# #                     print(f"📸 Extracted {len(image_paths)} page images from PDF.")
# #                     for img in image_paths:
# #                         vi = extract_text_from_image_with_vision(img)
# #                         page_content = ""
# #                         if vi["explanation"]:
# #                             page_content += "EXPLANATION:\n" + vi["explanation"] + "\n\n"
# #                         if vi["text"]:
# #                             page_content += "READABLE_TEXT:\n" + vi["text"] + "\n"
# #                         if not page_content.strip():
# #                             page_content = f"[Image at {img}] (no text extracted)"
# #                         documents.append(Document(page_content=page_content, metadata={"source": img, "is_image": True}))

# #             # ---------------- IMAGE ----------------
# #             elif file_lower.endswith((".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".gif")):
# #                 print(f"🖼 Processing image: {os.path.basename(file)}")
# #                 vi = extract_text_from_image_with_vision(file)
# #                 page_content = ""
# #                 if vi["explanation"]:
# #                     page_content += "EXPLANATION:\n" + vi["explanation"] + "\n\n"
# #                 if vi["text"]:
# #                     page_content += "READABLE_TEXT:\n" + vi["text"] + "\n"
# #                 if not page_content.strip():
# #                     page_content = f"[Image at {file}] (no text extracted)"
# #                 documents.append(Document(page_content=page_content, metadata={"source": file, "is_image": True}))

# #             # ---------------- TEXT ----------------
# #             elif file_lower.endswith(".txt"):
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
# # # Small helper: detect if a user query is image-related
# # # ----------------------------
# # def detect_image_query(query):
# #     keywords = [
# #         "diagram", "figure", "image", "figure", "chart", "graph", "plot",
# #         "label", "picture", "photo", "what does the image", "what does the figure",
# #         "read the text", "in the image", "in this image", "show the labels"
# #     ]
# #     q = query.lower()
# #     return any(k in q for k in keywords)

# # # ----------------------------
# # # RAG + Vision-aware run
# # # ----------------------------
# # def get_contextual_query(llm, chat_history, user_input):
# #     if not chat_history:
# #         return user_input
# #     context = "\n".join(
# #         [f"User: {m.content}" if isinstance(m, HumanMessage) else f"AI: {m.content}" for m in chat_history]
# #     )
# #     prompt = f"""
# # Reformulate this question to be self-contained, considering prior context:
# # Chat history:
# # {context}

# # Original question: {user_input}
# # """
# #     try:
# #         response = llm.invoke(prompt)
# #         return response.content if hasattr(response, "content") else str(response)
# #     except Exception:
# #         return user_input

# # def run_rag(llm, retriever, chat_history, user_input):
# #     """
# #     If query is image-related: prefer answers *from image* results.
# #     Otherwise run normal text-based RAG over retrieved docs.
# #     """
# #     # Make the query context-aware
# #     query = get_contextual_query(llm, chat_history, user_input)

# #     # retrieve
# #     # docs = retriever._get_relevant_documents(query)
# #     docs = retriever.invoke(query)


# #     if detect_image_query(query):
# #         # prioritize image docs
# #         image_docs = [d for d in docs if d.metadata.get("is_image") or str(d.metadata.get("source","")).lower().endswith((".jpg", ".png", ".jpeg"))]
# #         if image_docs:
# #             # use top image doc
# #             img_doc = image_docs[0]
# #             img_source = img_doc.metadata.get("source")
# #             print(f"🔎 Image-related question. Using image: {img_source}")

# #             # Call vision LLM to directly answer using the image (strong preference)
# #             try:
# #                 vision_llm = ChatOllama(model=VISION_MODEL, temperature=0.0)
# #                 response = vision_llm.invoke({
# #                     "images": [img_source],
# #                     "input": f"Use ONLY the image to answer the question below. If the image doesn't contain the answer, say you cannot find it.\n\nQuestion: {user_input}"
# #                 })
# #                 ans = response.content if hasattr(response, "content") else str(response)
# #                 if ans.strip():
# #                     return ans.strip()
# #             except Exception as e:
# #                 print(f"⚠️ Vision LLM answer failed: {e}")

# #             # If vision LLM failed to answer, try to answer using the image_doc.page_content (which contains explanation+ocr)
# #             fallback_context = img_doc.page_content
# #             prompt = f"""
# # You are an assistant. Use the following image-extracted context (explanation + OCR text) to answer the question.
# # If the answer is not present in this context, say "I don’t have that information in the uploaded documents."

# # Context:
# # {fallback_context}

# # Question: {user_input}
# # """
# #             try:
# #                 answer = llm.invoke(prompt)
# #                 return answer.content if hasattr(answer, "content") else str(answer)
# #             except Exception as e:
# #                 print(f"❌ Fallback LLM failed: {e}")
# #                 return "I couldn’t answer from the image."

# #     # ---------- Normal text RAG ----------
# #     if not docs:
# #         return "I couldn’t find relevant information in the uploaded documents."

# #     context = "\n\n".join([d.page_content for d in docs])
# #     print("\n📘 Retrieved Context Preview:\n", context[:500], "...\n")

# #     prompt = f"""
# # You are an expert assistant. Use the context to answer the question clearly.
# # If answer is not in the context, say: "I don’t have that information in the uploaded documents."

# # Context:
# # {context}

# # Question:
# # {user_input}
# # """
# #     response = llm.invoke(prompt)
# #     return response.content if hasattr(response, "content") else str(response)

# # # ----------------------------
# # # Chat loop (CLI)
# # # ----------------------------
# # def chat_loop(vectorstore):
# #     print("\n🤖 Offline RAG Chatbot Ready! Type '/exit' to quit.\n")

# #     llm = ChatOllama(model=LLM_MODEL, temperature=0.2)
# #     retriever = vectorstore.as_retriever(search_kwargs={"k": RETRIEVE_K})

# #     while True:
# #         user_input = input("You: ").strip()
# #         if user_input.lower() in ["/exit", "quit", "q"]:
# #             print("👋 Goodbye!")
# #             break

# #         result = run_rag(llm, retriever, chat_history.messages, user_input)

# #         print("\nBot:\n" + "-" * 60)
# #         print(result)
# #         print("-" * 60 + "\n")

# #         chat_history.add_message(HumanMessage(content=user_input))
# #         chat_history.add_message(AIMessage(content=result))

# #         # Trim history
# #         if len(chat_history.messages) > 20:
# #             chat_history.messages = chat_history.messages[-20:]

# # # ----------------------------
# # # Main
# # # ----------------------------
# # if __name__ == "__main__":
# #     print("\n=== Offline Vision + RAG Chatbot ===")
# #     print("Example input: data/report.pdf, notes.txt, diagram.png\n")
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








# import streamlit as st
# import os
# from pathlib import Path

# # LangChain / Ollama imports
# from langchain_community.document_loaders import PyPDFLoader, TextLoader, UnstructuredPDFLoader
# from langchain_text_splitters import RecursiveCharacterTextSplitter
# from langchain_ollama import ChatOllama, OllamaEmbeddings
# from langchain_community.vectorstores import FAISS
# from langchain_core.documents import Document
# from langchain_core.messages import HumanMessage, AIMessage
# from langchain_community.chat_message_histories import ChatMessageHistory

# # ----------------------------
# # Configurations
# # ----------------------------
# EMBEDDING_MODEL = "nomic-embed-text"
# LLM_MODEL = "llama3.1:8b"
# CHUNK_SIZE = 1000
# CHUNK_OVERLAP = 200
# RETRIEVE_K = 5

# # Session States
# if "vectorstore" not in st.session_state:
#     st.session_state.vectorstore = None

# if "chat_history" not in st.session_state:
#     st.session_state.chat_history = ChatMessageHistory()

# # ---------------------------------
# # Load & Index PDFs (NO OCR, NO IMAGES)
# # ---------------------------------
# def index_pdfs(uploaded_files):
#     documents = []

#     for uploaded in uploaded_files:
#         file_path = f"uploaded_{uploaded.name}"
#         with open(file_path, "wb") as f:
#             f.write(uploaded.read())

#         if uploaded.name.lower().endswith(".pdf"):
#             try:
#                 loader = PyPDFLoader(file_path)
#                 docs = loader.load()

#                 # Fallback for empty PDFs
#                 if all(len(d.page_content.strip()) == 0 for d in docs):
#                     loader = UnstructuredPDFLoader(file_path, mode="elements")
#                     docs = loader.load()

#             except:
#                 loader = UnstructuredPDFLoader(file_path, mode="elements")
#                 docs = loader.load()

#             for d in docs:
#                 documents.append(
#                     Document(page_content=d.page_content, metadata={"source": uploaded.name})
#                 )

#         elif uploaded.name.lower().endswith(".txt"):
#             loader = TextLoader(file_path)
#             docs = loader.load()
#             documents.extend(docs)

#     # No docs?
#     if not documents:
#         return None

#     # Split into chunks
#     splitter = RecursiveCharacterTextSplitter(
#         chunk_size=CHUNK_SIZE,
#         chunk_overlap=CHUNK_OVERLAP
#     )
#     chunks = splitter.split_documents(documents)

#     # Embeddings + FAISS
#     embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
#     vectorstore = FAISS.from_documents(chunks, embeddings)
#     return vectorstore


# # ---------------------------------
# # Contextual Query Reformulation
# # ---------------------------------
# def contextual_query(llm, chat_history, user_input):
#     if not chat_history.messages:
#         return user_input

#     past = "\n".join(
#         [f"User: {m.content}" if isinstance(m, HumanMessage) else f"AI: {m.content}"
#          for m in chat_history.messages]
#     )

#     prompt = f"""
# Rewrite the following question so it is self-contained, using the conversation context.

# Conversation:
# {past}

# Original Question: {user_input}
# """

#     try:
#         result = llm.invoke(prompt)
#         return result.content
#     except:
#         return user_input


# # ---------------------------------
# # RAG Pipeline
# # ---------------------------------
# def run_rag(llm, retriever, chat_history, user_input):

#     reformulated_q = contextual_query(llm, chat_history, user_input)

#     docs = retriever.invoke(reformulated_q)
#     if not docs:
#         return "I couldn’t find relevant information in the uploaded documents."

#     context = "\n\n".join([d.page_content for d in docs])

#     prompt = f"""
# Answer strictly using the context below. If the answer is not present, say:
# "I don’t have that information in the uploaded documents."

# Context:
# {context}

# Question:
# {user_input}
# """

#     answer = llm.invoke(prompt)
#     return answer.content


# # ---------------------------------
# # Streamlit UI
# # ---------------------------------
# st.title("📄 Offline RAG Chatbot (Ollama • Llama 3.1 • FAISS)")
# st.write("Completely offline | Accurate retrieval | GPU supported")

# # 1️⃣ Upload area
# uploaded_files = st.file_uploader(
#     "Upload PDF or TXT files (Only first upload will be indexed)",
#     type=["pdf", "txt"],
#     accept_multiple_files=True
# )

# if st.button("📚 Index Documents"):
#     with st.spinner("Indexing..."):
#         st.session_state.vectorstore = index_pdfs(uploaded_files)

#     if st.session_state.vectorstore:
#         st.success("Documents indexed successfully!")
#     else:
#         st.error("Failed to index documents.")

# # 2️⃣ Chat section
# st.subheader("💬 Chat with your documents")

# user_input = st.text_input("Ask a question:")

# if st.button("Send") and user_input:
#     if not st.session_state.vectorstore:
#         st.error("Please upload and index documents first!")
#     else:
#         llm = ChatOllama(model=LLM_MODEL, temperature=0.2)
#         retriever = st.session_state.vectorstore.as_retriever(
#             search_kwargs={"k": RETRIEVE_K}
#         )

#         response = run_rag(
#             llm,
#             retriever,
#             st.session_state.chat_history,
#             user_input
#         )

#         # Update Memory
#         st.session_state.chat_history.add_message(HumanMessage(content=user_input))
#         st.session_state.chat_history.add_message(AIMessage(content=response))

#         st.write("### 🧠 Chatbot:")
#         st.write(response)

# # 3️⃣ Show conversation history
# with st.expander("📝 Conversation History"):
#     for msg in st.session_state.chat_history.messages:
#         if isinstance(msg, HumanMessage):
#             st.markdown(f"**You:** {msg.content}")
#         else:
#             st.markdown(f"**Bot:** {msg.content}")








import streamlit as st
from pdf2image import convert_from_bytes
import base64
from io import BytesIO
from PIL import Image
import fitz  # PyMuPDF
from langchain_ollama import ChatOllama
from sentence_transformers import SentenceTransformer, util
import pytesseract
import shutil

# -------------------- Config --------------------
VISION_MODEL = "qwen2.5vl:7b"
LLM_MODEL = "llama3.1:8b"
EMBED_MODEL = "all-MiniLM-L6-v2"
POPLER_PATH = r"C:/Users/user/Downloads/Release-25.11.0-0 (1)/poppler-25.11.0/Library/bin"

# -------------------- Load embedding model safely on CPU --------------------
# Avoid meta tensor issues by using only device="cpu"
embed_model = SentenceTransformer(EMBED_MODEL, device="cpu")

# Check Tesseract availability
if shutil.which("tesseract") is None:
    st.warning("⚠️ Tesseract not found. OCR will be skipped. Only vision captions will be used.")
    OCR_ENABLED = False
else:
    OCR_ENABLED = True

# -------------------- Helper Functions --------------------
def pil_to_b64(img: Image.Image):
    buf = BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")

def vision_caption(image_b64: str):
    llm = ChatOllama(model=VISION_MODEL, temperature=0.1)
    msg = [{
        "role": "user",
        "content": [
            {"type": "text", "text": "Describe this image briefly in one sentence."},
            {"type": "image_url", "image_url": f"data:image/png;base64,{image_b64}"}
        ]
    }]
    resp = llm.invoke(msg)
    return resp.content.strip()

def ask_vision_question(image_b64: str, question: str):
    llm = ChatOllama(model=VISION_MODEL)
    msg = [{
        "role": "user",
        "content": [
            {"type": "text", "text": "Answer ONLY using details visible in this image."},
            {"type": "text", "text": "Question: " + question},
            {"type": "image_url", "image_url": f"data:image/png;base64,{image_b64}"}
        ]
    }]
    resp = llm.invoke(msg)
    return resp.content

def ocr_image(image: Image.Image):
    return pytesseract.image_to_string(image)

def is_image_question(question: str):
    """Detect if the question is about image/figure/table/photo"""
    keywords = ["image", "figure", "photo", "diagram", "picture", "scan", "graph", "chart"]
    return any(k in question.lower() for k in keywords)

# -------------------- Streamlit UI --------------------
st.title("📄 Hybrid OCR + Vision PDF QA (Optimized)")

uploaded_pdf = st.file_uploader("Upload PDF (Text + Scanned Pages)", type=["pdf"])
if not uploaded_pdf:
    st.stop()

st.info("Processing PDF (text + images + captions + OCR)...")
pdf_bytes = uploaded_pdf.getvalue()
doc = fitz.open(stream=pdf_bytes, filetype="pdf")

# Convert all pages to images
try:
    converted_images = convert_from_bytes(pdf_bytes, dpi=200, fmt="png", poppler_path=POPLER_PATH)
except:
    st.error("Poppler conversion failed. Check poppler_path.")
    st.stop()

# -------------------- Preprocess Pages --------------------
image_pages = []
image_b64_list = []
page_texts = []
page_captions = []
hybrid_texts = []

for i, page in enumerate(doc):
    text = page.get_text().strip()
    if len(text) < 20:  # scanned/image page
        img = converted_images[i]
        b64 = pil_to_b64(img)
        image_pages.append(img)
        image_b64_list.append(b64)

        with st.spinner(f"Captioning & OCR for page {i+1}..."):
            cap = vision_caption(b64)
            if OCR_ENABLED:
                ocr_text = ocr_image(img)
                hybrid_text = cap + " " + ocr_text
            else:
                ocr_text = ""
                hybrid_text = cap

        page_texts.append(ocr_text)
        page_captions.append(cap)
        hybrid_texts.append(hybrid_text)
    else:  # text page
        image_pages.append(None)
        image_b64_list.append(None)
        page_texts.append(text)
        page_captions.append("")
        hybrid_texts.append(text)

st.success(f"Processed {len(doc)} pages ({len([i for i in image_pages if i])} image pages).")

# -------------------- Question Answering --------------------
question = st.text_input("Ask a question:")

if st.button("Answer"):
    if not question:
        st.warning("Enter a question first.")
        st.stop()

    # Determine question type
    if is_image_question(question):
        candidate_indices = [i for i, img in enumerate(image_pages) if img is not None]
    else:
        candidate_indices = [i for i, img in enumerate(image_pages) if img is None]

    if not candidate_indices:
        st.warning("No relevant pages found for this question type.")
        st.stop()

    # Compute embeddings only for candidate pages
    candidate_texts = [hybrid_texts[i] for i in candidate_indices]
    question_emb = embed_model.encode(question, convert_to_tensor=True)
    page_embs = embed_model.encode(candidate_texts, convert_to_tensor=True)
    scores = util.cos_sim(question_emb, page_embs)[0]
    topk = min(3, len(candidate_indices))
    top_local_indices = scores.topk(topk).indices.tolist()
    top_indices = [candidate_indices[i] for i in top_local_indices]

    # Decide answer method
    chosen_images = [image_b64_list[i] for i in top_indices if image_b64_list[i] is not None]
    chosen_texts = [page_texts[i] for i in top_indices]

    if chosen_images:
        st.info("Qwen answering using image pages...")
        answers = []
        for img_b64, ocr_text in zip(chosen_images, chosen_texts):
            ans = ask_vision_question(img_b64, question)
            answers.append(ans)
        answer = "\n\n".join(answers)
    else:
        st.info("Text-only pages. LLaMA answering using context...")
        llm = ChatOllama(model=LLM_MODEL, temperature=0.2)
        context = "\n\n".join([page_texts[i] for i in top_indices])
        prompt = f"Answer using the context below. If not present, say 'I don't know.'\n\nContext:\n{context}\n\nQuestion:\n{question}"
        answer = llm.invoke(prompt).content

    st.subheader("🧠 Answer:")
    st.write(answer)

    st.subheader("📌 Pages Used:")
    for idx in top_indices:
        if image_pages[idx]:
            st.image(image_pages[idx], caption=f"Page {idx+1} (image)", use_container_width=True)
        else:
            st.text(f"Page {idx+1} (text-only)")

