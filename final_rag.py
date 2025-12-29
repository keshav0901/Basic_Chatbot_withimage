# import os
# import base64
# from io import BytesIO
# from typing import List, Tuple, Optional

# import streamlit as st
# from PIL import Image
# import fitz  # PyMuPDF
# import shutil
# import pytesseract

# from langchain_ollama import ChatOllama
# from sentence_transformers import SentenceTransformer, util

# # ---------------- MEMORY FOR CONTEXT -----------------
# if "chat_history" not in st.session_state:
#     st.session_state.chat_history = []  # list of {"q": "...", "a": "..."}


# # Optional reranker
# try:
#     from sentence_transformers import CrossEncoder
#     RERANKER_AVAILABLE = True
# except:
#     RERANKER_AVAILABLE = False

# # ---------------- CONFIG -----------------
# VISION_MODEL = "qwen2.5vl:7b"  # for images
# LLM_MODEL = "llama3.1:8b"  # for text
# EMBED_MODEL = "all-MiniLM-L6-v2"

# FORCE_QWEN_CPU = True
# CHUNK_SIZE = 600
# PAGE_ZOOM = 2.0

# # --------------- Load embedding model ----------------
# @st.cache_resource
# def load_embedder():
#     model = SentenceTransformer(EMBED_MODEL)
#     model.to("cpu")
#     return model

# embed_model = load_embedder()

# # optional reranker
# reranker = None
# if RERANKER_AVAILABLE:
#     try:
#         reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
#     except:
#         reranker = None

# # ---------------- HELPER FUNCTIONS -----------------
# def is_image_question(q: str) -> bool:
#     kws = ["figure", "image", "picture", "graph", "chart", "diagram"]
#     return any(k in q.lower() for k in kws)

# def render_page_img(page):
#     pix = page.get_pixmap(matrix=fitz.Matrix(PAGE_ZOOM, PAGE_ZOOM))
#     return pix.tobytes("png")

# def pil_to_b64(img_bytes):
#     return base64.b64encode(img_bytes).decode("utf-8")

# # def qwen_answer(img_b64, question):
# #     options = {"gpu": False} if FORCE_QWEN_CPU else {}
# #     llm = ChatOllama(model=VISION_MODEL, options=options)
# #     msg = [{
# #         "role": "user",
# #         "content": [
# #             {"type": "text", "text": question},
# #             {"type": "image_url", "image_url": f"data:image/png;base64,{img_b64}"}
# #         ]
# #     }]
# #     return llm.invoke(msg).content

# def qwen_answer(img_b64, question):
#     options = {"gpu": False} if FORCE_QWEN_CPU else {}

#     # Build short-term memory context
#     memory = ""
#     for turn in st.session_state.chat_history[-5:]:
#         memory += f"User: {turn['q']}\nAssistant: {turn['a']}\n"

#     llm = ChatOllama(model=VISION_MODEL, options=options)
#     msg = [{
#         "role": "user",
#         "content": [
#             {"type": "text", "text": f"{memory}\nCurrent Question: {question}"},
#             {"type": "image_url", "image_url": f"data:image/png;base64,{img_b64}"}
#         ]
#     }]
#     return llm.invoke(msg).content


# # def text_llm_answer(context, question):
# #     llm = ChatOllama(model=LLM_MODEL)
# #     prompt = f"Context:\n{context}\n\nQuestion: {question}\nAnswer:"
# #     return llm.invoke(prompt).content


# def text_llm_answer(context, question):
#     llm = ChatOllama(model=LLM_MODEL)

#     # Add short-term conversation memory
#     memory = ""
#     for turn in st.session_state.chat_history[-5:]:
#         memory += f"User: {turn['q']}\nAssistant: {turn['a']}\n"

#     prompt = (
#         f"You are a helpful assistant. Use memory + context.\n\n"
#         f"Chat Memory:\n{memory}\n"
#         f"Context:\n{context}\n\n"
#         f"User Question: {question}\n"
#         f"Assistant Answer:"
#     )

#     return llm.invoke(prompt).content

# # ---------------- PDF PROCESSING (CACHED) -------------
# @st.cache_data
# def process_pdf(pdf_bytes):
#     doc = fitz.open(stream=pdf_bytes, filetype="pdf")
#     texts = []
#     imgs = []
#     ocrs = []

#     for page in doc:
#         t = page.get_text().strip()
#         if not t and shutil.which("tesseract"):
#             img = render_page_img(page)
#             ocr = pytesseract.image_to_string(Image.open(BytesIO(img))).strip()
#             t = ocr
#         texts.append(t)

#         pg_imgs = []
#         pg_ocrs = []
#         img_bytes = render_page_img(page)
#         pg_imgs.append(img_bytes)

#         if shutil.which("tesseract"):
#             pg_ocrs.append(pytesseract.image_to_string(Image.open(BytesIO(img_bytes))))
#         else:
#             pg_ocrs.append("")
#         imgs.append(pg_imgs)
#         ocrs.append(pg_ocrs)

#     return texts, imgs, ocrs

# # ================= STREAMLIT UI =====================
# st.title("📄 Hybrid PDF Q&A — LLaMA + Qwen-VL")
# pdf = st.file_uploader("Upload PDF", type=["pdf"])

# if not pdf:
#     st.stop()

# pdf_bytes = pdf.getvalue()

# with st.spinner("Processing PDF… cached for speed…"):
#     page_texts, page_imgs, page_ocrs = process_pdf(pdf_bytes)

# num_pages = len(page_texts)
# st.success(f"Loaded {num_pages} pages.")

# # Precompute embeddings
# @st.cache_data
# def embed_pages(texts):
#     return embed_model.encode(texts, convert_to_tensor=True)

# page_embs = embed_pages(tuple(page_texts))

# question = st.text_input("Ask any question from PDF:")

# clicked = st.button("Answer")

# if clicked:
#     if not question.strip():
#         st.warning("Please ask a question.")
#         st.stop()

#     # ------------ IMAGE TYPE QUESTION ---------------
#     if is_image_question(question):
#         st.info("🖼 Using Qwen Vision model")

#         q_emb = embed_model.encode(question, convert_to_tensor=True)
#         sims = util.cos_sim(q_emb, page_embs)[0]
#         best_page = int(sims.argmax().item())

#         img_data = page_imgs[best_page][0]
#         img_b64 = pil_to_b64(img_data)

#         st.image(Image.open(BytesIO(img_data)), caption=f"Selected Page {best_page+1}")

#         with st.spinner("Analyzing image…"):
#             ans = qwen_answer(img_b64, question)

#         st.subheader("Answer:")
#         st.write(ans)
#         st.session_state.chat_history.append({"q": question, "a": ans})


#     # ------------ TEXT TYPE QUESTION ---------------
#     else:
#         st.info("📖 Using LLaMA Text Model")

#         q_emb = embed_model.encode(question, convert_to_tensor=True)
#         sims = util.cos_sim(q_emb, page_embs)[0]

#         top_k = min(3, sims.shape[0])
#         _, idxs = sims.topk(top_k)
#         selected = idxs.tolist()

#         context = "\n\n".join([f"[Page {i+1}]\n{page_texts[i]}" for i in selected])

#         with st.spinner("Generating answer…"):
#             ans = text_llm_answer(context, question)

#         st.subheader("Answer:")
#         st.write(ans)
#         st.session_state.chat_history.append({"q": question, "a": ans})


#         st.caption("Pages used: " + ", ".join(str(i+1) for i in selected))








import os
import base64
from io import BytesIO
from typing import List, Tuple, Optional

import streamlit as st
from PIL import Image
import fitz  # PyMuPDF
import shutil
import pytesseract

from langchain_ollama import ChatOllama
from sentence_transformers import SentenceTransformer, util

# ---------------- MEMORY FOR CONTEXT -----------------
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []  # list of {"q": "...", "a": "..."}


# Optional reranker
try:
    from sentence_transformers import CrossEncoder
    RERANKER_AVAILABLE = True
except:
    RERANKER_AVAILABLE = False

# ---------------- CONFIG -----------------
VISION_MODEL = "qwen2.5vl:7b"  # for images
LLM_MODEL = "llama3.1:8b"  # for text
EMBED_MODEL = "all-MiniLM-L6-v2"

FORCE_QWEN_CPU = True
CHUNK_SIZE = 600
PAGE_ZOOM = 2.0

# --------------- Load embedding model ----------------
@st.cache_resource
def load_embedder():
    model = SentenceTransformer(EMBED_MODEL)
    model.to("cpu")
    return model

embed_model = load_embedder()

# optional reranker
reranker = None
if RERANKER_AVAILABLE:
    try:
        reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
    except:
        reranker = None

# ---------------- HELPER FUNCTIONS -----------------
def is_image_question(q: str) -> bool:
    kws = ["figure", "image", "picture", "graph", "chart", "diagram"]
    return any(k in q.lower() for k in kws)

def render_page_img(page):
    pix = page.get_pixmap(matrix=fitz.Matrix(PAGE_ZOOM, PAGE_ZOOM))
    return pix.tobytes("png")

def pil_to_b64(img_bytes):
    return base64.b64encode(img_bytes).decode("utf-8")


def qwen_answer(img_b64, question):
    options = {"gpu": False} if FORCE_QWEN_CPU else {}

    # Build short-term memory context
    memory = ""
    for turn in st.session_state.chat_history[-5:]:
        memory += f"User: {turn['q']}\nAssistant: {turn['a']}\n"

    llm = ChatOllama(model=VISION_MODEL, options=options)
    msg = [{
        "role": "user",
        "content": [
            {"type": "text", "text": f"{memory}\nCurrent Question: {question}"},
            {"type": "image_url", "image_url": f"data:image/png;base64,{img_b64}"}
        ]
    }]
    return llm.invoke(msg).content


def text_llm_answer(context, question):
    llm = ChatOllama(model=LLM_MODEL)

    # Add short-term conversation memory
    memory = ""
    for turn in st.session_state.chat_history[-5:]:
        memory += f"User: {turn['q']}\nAssistant: {turn['a']}\n"

    prompt = (
        f"You are a helpful assistant. Use memory + context.\n\n"
        f"Chat Memory:\n{memory}\n"
        f"Context:\n{context}\n\n"
        f"User Question: {question}\n"
        f"Assistant Answer:"
    )

    return llm.invoke(prompt).content

# ---------------- PDF PROCESSING (CACHED) -------------
@st.cache_data
def process_pdf(pdf_bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    texts = []
    imgs = []
    ocrs = []

    for page in doc:
        t = page.get_text().strip()
        if not t and shutil.which("tesseract"):
            img = render_page_img(page)
            ocr = pytesseract.image_to_string(Image.open(BytesIO(img))).strip()
            t = ocr
        texts.append(t)

        pg_imgs = []
        pg_ocrs = []
        img_bytes = render_page_img(page)
        pg_imgs.append(img_bytes)

        if shutil.which("tesseract"):
            pg_ocrs.append(pytesseract.image_to_string(Image.open(BytesIO(img_bytes))))
        else:
            pg_ocrs.append("")
        imgs.append(pg_imgs)
        ocrs.append(pg_ocrs)

    return texts, imgs, ocrs

# ================= CHAT UI DISPLAY =====================
# ================= LEFT SIDEBAR - CHAT HISTORY =====================
with st.sidebar:
    st.markdown("## 💬 Chat History")

    if st.session_state.chat_history:
        for i, turn in enumerate(st.session_state.chat_history):
            st.markdown(f"""
            <div style="
                background-color: #ffffff;
                border: 1px solid #dadada;
                border-radius: 8px;
                color: black;
                padding: 8px 12px;
                margin: 4px 0;
                font-size: 14px;
                cursor: pointer;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            ">
                <b>Q{i+1}:</b> {turn['q']}
            </div>
            """, unsafe_allow_html=True)

        if st.button("🗑 Clear History"):
            st.session_state.chat_history = []
            st.rerun()
    else:
        st.info("Ask a question to build history!")

# ================= CHAT UI DISPLAY (ChatGPT Style) =====================
# ================= CHAT DISPLAY UI =====================
def render_chat():
    chat_container = st.container()
    with chat_container:
        for turn in st.session_state.chat_history:
            # User bubble (Right)
            st.markdown(f"""
            <div style="display: flex; justify-content: flex-end; width: 100%; margin: 8px 0;">
                <div style="
                    background-color: #007AFF;
                    color: white;
                    padding: 12px 16px;
                    font-size: 16px;
                    border-radius: 18px 18px 4px 18px;
                    max-width: 70%;
                    line-height: 1.4;
                ">
                    {turn['q']}
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Assistant bubble (Left)
            st.markdown(f"""
            <div style="display: flex; justify-content: flex-start; width: 100%; margin: 8px 0;">
                <div style="
                    background-color: #f2f2f2;
                    color: black;
                    padding: 12px 16px;
                    font-size: 16px;
                    border-radius: 18px 18px 18px 4px;
                    border: 1px solid #e5e5e5;
                    max-width: 70%;
                    line-height: 1.4;
                ">
                    {turn['a']}
                </div>
            </div>
            """, unsafe_allow_html=True)

# ================= STREAMLIT UI =====================
st.title("📄 Hybrid PDF Q&A — LLaMA + Qwen-VL")
pdf = st.file_uploader("Upload PDF", type=["pdf"])

if not pdf:
    st.stop()

pdf_bytes = pdf.getvalue()

with st.spinner("Processing PDF… cached for speed…"):
    page_texts, page_imgs, page_ocrs = process_pdf(pdf_bytes)

num_pages = len(page_texts)
st.success(f"Loaded {num_pages} pages.")
render_chat()  # 🔥 Show the chat history at the top

# Precompute embeddings
@st.cache_data
def embed_pages(texts):
    return embed_model.encode(texts, convert_to_tensor=True)

page_embs = embed_pages(tuple(page_texts))

question = st.text_input("Ask any question from PDF:")
clicked = st.button("Answer")

if clicked:
    if not question.strip():
        st.warning("Please ask a question.")
        st.stop()

    # ------------ IMAGE TYPE QUESTION ---------------
    if is_image_question(question):
        st.info("🖼 Using Qwen Vision model")

        q_emb = embed_model.encode(question, convert_to_tensor=True)
        sims = util.cos_sim(q_emb, page_embs)[0]
        best_page = int(sims.argmax().item())

        img_data = page_imgs[best_page][0]
        img_b64 = pil_to_b64(img_data)

        st.image(Image.open(BytesIO(img_data)), caption=f"Selected Page {best_page+1}")

        with st.spinner("Analyzing image…"):
            ans = qwen_answer(img_b64, question)

        st.session_state.chat_history.append({"q": question, "a": ans})
        st.rerun()

    # ------------ TEXT TYPE QUESTION ---------------
    else:
        st.info("📖 Using LLaMA Text Model")

        q_emb = embed_model.encode(question, convert_to_tensor=True)
        sims = util.cos_sim(q_emb, page_embs)[0]

        top_k = min(3, sims.shape[0])
        _, idxs = sims.topk(top_k)
        selected = idxs.tolist()

        context = "\n\n".join([f"[Page {i+1}]\n{page_texts[i]}" for i in selected])

        with st.spinner("Generating answer…"):
            ans = text_llm_answer(context, question)

        st.session_state.chat_history.append({"q": question, "a": ans})
        st.rerun()
