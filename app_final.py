# # # fast_highdpi_hybrid_pdf_qa.py
# # import streamlit as st
# # from io import BytesIO
# # from PIL import Image
# # import fitz  # PyMuPDF
# # import base64
# # import shutil
# # import pytesseract
# # from langchain_ollama import ChatOllama
# # from sentence_transformers import SentenceTransformer, util
# # from typing import List, Tuple

# # # -------------------- CONFIG --------------------
# # VISION_MODEL = "qwen2.5vl:7b"   # as requested
# # LLM_MODEL = "llama3.1:8b"
# # EMBED_MODEL = "all-MiniLM-L6-v2"  # for text/OCR similarity

# # # NOTE: set this to your poppler bin if required by pdf2image (not used here)
# # POPLER_PATH = r"C:/Users/user/Downloads/Release-25.11.0-0 (1)/poppler-25.11.0/Library/bin"

# # # How much to zoom when rendering page to bitmap (higher => larger image)
# # # 3.0 ≈ ~300 DPI depending on source; 4.0 ≈ ~400 DPI (increase if labels are small)
# # PAGE_ZOOM = 3.5

# # # -------------------- CACHING / MODELS --------------------
# # @st.cache_resource(show_spinner=False)
# # def load_text_embedder(name: str = EMBED_MODEL):
# #     model = SentenceTransformer(name)
# #     try:
# #         model.to("cpu")
# #     except Exception:
# #         pass
# #     return model

# # embed_model = load_text_embedder()

# # # -------------------- HELPERS --------------------
# # def pil_to_b64(img: Image.Image) -> str:
# #     buf = BytesIO()
# #     img.save(buf, format="PNG")
# #     return base64.b64encode(buf.getvalue()).decode("utf-8")

# # def qwen_image_answer(image_b64: str, question: str) -> str:
# #     """Call Qwen-VL for a single image and question. Uses the model you selected."""
# #     llm = ChatOllama(model=VISION_MODEL)
# #     system = "You are a precise vision assistant. Answer using only the information visible in the supplied image. If asked to read labels, return exact text of labels and arrows."
# #     msg = [{
# #         "role": "user",
# #         "content": [
# #             {"type":"text", "text": system},
# #             {"type":"text", "text": question},
# #             {"type":"image_url", "image_url": f"data:image/png;base64,{image_b64}"}
# #         ]
# #     }]
# #     resp = llm.invoke(msg)
# #     return resp.content

# # def llm_text_answer(context: str, question: str) -> str:
# #     llm = ChatOllama(model=LLM_MODEL)
# #     prompt = f"Answer using only the context below. If the answer is not present, say 'I don't know.'\n\nContext:\n{context}\n\nQuestion:\n{question}"
# #     return llm.invoke(prompt).content

# # def is_image_question(question: str) -> bool:
# #     kws = ["figure","image","diagram","photo","picture","pic","chart","graph","scan","draw","label"]
# #     return any(k in question.lower() for k in kws)

# # # High-res rasterization of a page using PyMuPDF
# # def render_page_highres(page, zoom: float = PAGE_ZOOM) -> bytes:
# #     mat = fitz.Matrix(zoom, zoom)
# #     pix = page.get_pixmap(matrix=mat, alpha=False)
# #     return pix.tobytes("png")

# # # Extract embedded images from PDF page (returns list of (PIL.Image, bytes))
# # def extract_embedded_images(page, doc, zoom_for_raster: float = PAGE_ZOOM) -> List[Tuple[Image.Image, bytes]]:
# #     imgs = []
# #     for imginfo in page.get_images(full=True):
# #         xref = imginfo[0]
# #         pix = fitz.Pixmap(doc, xref)
# #         if pix.n < 5:  # RGB
# #             img_bytes = pix.tobytes("png")
# #         else:
# #             pix2 = fitz.Pixmap(fitz.csRGB, pix)
# #             img_bytes = pix2.tobytes("png")
# #         pil_img = Image.open(BytesIO(img_bytes)).convert("RGB")
# #         imgs.append((pil_img, img_bytes))
# #     return imgs

# # # -------------------- PDF PREPROCESSING (heavy work but cached) --------------------
# # @st.cache_data(show_spinner=False)
# # def preprocess_pdf(pdf_bytes: bytes, do_ocr: bool = True) -> Tuple[List[str], List[List[bytes]], List[List[str]]]:
# #     """
# #     Returns:
# #       page_texts: list of extracted page text (from PDF vector text)
# #       page_images_bytes: per-page list of image bytes (high-res); if no embedded images, includes rasterized page image
# #       page_images_ocr: per-page list of OCR texts (one per image) — empty strings if OCR disabled or no images
# #     """
# #     doc = fitz.open(stream=pdf_bytes, filetype="pdf")
# #     page_texts = []
# #     page_images_bytes = []
# #     page_images_ocr = []

# #     for i, page in enumerate(doc):
# #         # 1) extract vector text on page
# #         txt = page.get_text().strip()
# #         page_texts.append(txt)

# #         # 2) extract embedded images (if any)
# #         embedded = extract_embedded_images(page, doc, zoom_for_raster=PAGE_ZOOM)

# #         imgs_bytes = []
# #         imgs_ocr = []

# #         if embedded:
# #             # convert each embedded image to high-res PNG bytes (the embedded bytes are used)
# #             for pil_img, img_bytes in embedded:
# #                 imgs_bytes.append(img_bytes)
# #                 if do_ocr and shutil.which("tesseract"):
# #                     try:
# #                         ocr_txt = pytesseract.image_to_string(pil_img)
# #                     except Exception:
# #                         ocr_txt = ""
# #                 else:
# #                     ocr_txt = ""
# #                 imgs_ocr.append(ocr_txt)
# #         else:
# #             # fallback: rasterize the whole page at high DPI (so diagrams are captured)
# #             try:
# #                 raster_bytes = render_page_highres(page, zoom=PAGE_ZOOM)
# #                 imgs_bytes.append(raster_bytes)
# #                 if do_ocr and shutil.which("tesseract"):
# #                     pil_img = Image.open(BytesIO(raster_bytes)).convert("RGB")
# #                     try:
# #                         ocr_txt = pytesseract.image_to_string(pil_img)
# #                     except Exception:
# #                         ocr_txt = ""
# #                 else:
# #                     ocr_txt = ""
# #                 imgs_ocr.append(ocr_txt)
# #             except Exception:
# #                 # if rendering fails, keep empty
# #                 pass

# #         page_images_bytes.append(imgs_bytes)
# #         page_images_ocr.append(imgs_ocr)

# #     return page_texts, page_images_bytes, page_images_ocr

# # # -------------------- UI --------------------
# # st.set_page_config(layout="wide")
# # st.title("📄 High-DPI Hybrid PDF QA — LLaMA (text) + Qwen-VL (image)")

# # uploaded = st.file_uploader("Upload PDF", type=["pdf"])
# # if not uploaded:
# #     st.info("Upload a PDF that contains the diagram/image you asked about.")
# #     st.stop()

# # # Option: enable/disable OCR at preprocessing (default: enabled if tesseract exists)
# # default_ocr = shutil.which("tesseract") is not None
# # ocr_toggle = st.checkbox("Enable OCR during preprocessing (helps find images by text)", value=default_ocr,
# #                          help="If you enable and Tesseract is installed, the app will run OCR on images at preprocess time. This improves matching but can be slower.")

# # with st.spinner("Preprocessing PDF (high-res render + optional OCR). This runs once and is cached..."):
# #     pdf_bytes = uploaded.getvalue()
# #     page_texts, page_images_bytes, page_images_ocr = preprocess_pdf(pdf_bytes, do_ocr=ocr_toggle)

# # st.success("Preprocessing finished.")

# # # Show quick summary
# # num_pages = len(page_texts)
# # num_images_per_page = [len(x) for x in page_images_bytes]
# # st.write(f"Pages: {num_pages} — images per page: {num_images_per_page}")

# # # Build searchable image OCR corpus (flattened) and map indices
# # flat_image_bytes = []
# # flat_image_ocr = []
# # flat_index_to_page = []  # map flat image idx -> (page_idx, image_idx_in_page)
# # for p_idx, imgs in enumerate(page_images_bytes):
# #     for img_idx, img_bytes in enumerate(imgs):
# #         flat_index_to_page.append((p_idx, img_idx))
# #         flat_image_bytes.append(img_bytes)
# #         # OCR text present?
# #         ocr_text = page_images_ocr[p_idx][img_idx] if (p_idx < len(page_images_ocr) and img_idx < len(page_images_ocr[p_idx])) else ""
# #         flat_image_ocr.append(ocr_text)

# # # Precompute embeddings for page texts (for text retrieval). Cached by function, but we can compute lazily here:
# # @st.cache_data(show_spinner=False)
# # def embed_text_list(texts: Tuple[str]):
# #     return embed_model.encode(list(texts), convert_to_tensor=True)

# # page_texts_tuple = tuple(page_texts)
# # page_text_embs = embed_text_list(page_texts_tuple)

# # # Precompute embeddings for image OCR texts (only for images that have OCR text)
# # flat_image_ocr_tuple = tuple(flat_image_ocr)
# # if any(t.strip() for t in flat_image_ocr):
# #     @st.cache_data(show_spinner=False)
# #     def embed_image_ocr_list(texts: Tuple[str]):
# #         return embed_model.encode(list(texts), convert_to_tensor=True)
# #     image_ocr_embs = embed_image_ocr_list(flat_image_ocr_tuple)
# # else:
# #     image_ocr_embs = None

# # # -------------------- QUESTION & ANSWERING --------------------
# # question = st.text_input("Ask your question about the PDF or an image in it:")

# # if st.button("Answer"):
# #     if not question.strip():
# #         st.warning("Please type a question.")
# #         st.stop()

# #     # Decide which path: image-question or text-question
# #     if is_image_question(question):
# #         st.info("Detected an image-related question → using Qwen-VL for image reasoning.")
# #         # 1) If we have image OCR texts and embeddings, use text similarity to pick best image
# #         chosen_flat_idx = None

# #         if image_ocr_embs is not None:
# #             q_emb = embed_model.encode(question, convert_to_tensor=True)
# #             sims = util.cos_sim(q_emb, image_ocr_embs)[0]
# #             # pick best OCR-match image
# #             topk = min(1, sims.shape[0])
# #             if topk > 0:
# #                 chosen_flat_idx = int(sims.topk(1).indices.item())
# #                 # if best score is very low (no overlap), we may fallback to page text matching
# #                 best_score_value = float(sims.topk(1).values.item())
# #                 if best_score_value < 0.05:
# #                     chosen_flat_idx = None

# #         # 2) If OCR-based selection not possible/fails -> fallback to matching question to page text, then choose first image on that page
# #         if chosen_flat_idx is None:
# #             # embed question and compare to page texts
# #             q_emb = embed_model.encode(question, convert_to_tensor=True)
# #             page_sims = util.cos_sim(q_emb, page_text_embs)[0]
# #             best_page_idx = int(page_sims.topk(1).indices.item())
# #             # choose first image on that page (if exists)
# #             if len(page_images_bytes[best_page_idx]) > 0:
# #                 chosen_flat_idx = None
# #                 # map page->flat idx
# #                 for flat_idx, (p, img_idx) in enumerate(flat_index_to_page):
# #                     if p == best_page_idx and img_idx == 0:
# #                         chosen_flat_idx = flat_idx
# #                         break
# #                 if chosen_flat_idx is None:
# #                     st.error("No image found on the most relevant page.")
# #                     st.stop()
# #             else:
# #                 st.error("Could not find a suitable image for the question.")
# #                 st.stop()

# #         # Now we have chosen_flat_idx
# #         page_idx, img_idx_in_page = flat_index_to_page[chosen_flat_idx]
# #         chosen_img_bytes = flat_image_bytes[chosen_flat_idx]
# #         chosen_img_b64 = base64.b64encode(chosen_img_bytes).decode("utf-8")

# #         # Show which model is used
# #         st.subheader("Model Used:")
# #         st.success("Qwen2.5-VL (image model)")

# #         # Optionally show OCR of selected image (if available)
# #         selected_ocr_text = flat_image_ocr[chosen_flat_idx].strip()
# #         if selected_ocr_text:
# #             st.markdown("**OCR (selected image):**")
# #             st.text(selected_ocr_text)

# #         # Call Qwen for the single selected image
# #         with st.spinner("Qwen is analyzing the selected image..."):
# #             qwen_answer = qwen_image_answer(chosen_img_b64, question)

# #         st.subheader("Answer (from selected image):")
# #         st.write(qwen_answer)

# #         st.subheader(f"Selected image — page {page_idx+1}, image #{img_idx_in_page+1}:")
# #         st.image(Image.open(BytesIO(chosen_img_bytes)), use_container_width=True)

# #     else:
# #         # Text question → normal text RAG via LLaMA
# #         # st.info("Detected a text question → using LLaMA (text model).")
# #         # q_emb = embed_model.encode(question, convert_to_tensor=True)
# #         # sims = util.cos_sim(q_emb, page_text_embs)[0]
# #         # best_page = int(sims.topk(1).indices.item())

# #         # st.subheader("Model Used:")
# #         # st.success("LLaMA (text model)")

# #         # context = page_texts[best_page]
# #         # with st.spinner("LLaMA is answering using the selected page text..."):
# #         #     text_answer = llm_text_answer(context, question)

# #         # st.subheader("Answer (from selected page):")
# #         # st.write(text_answer)

# #         # st.subheader("Selected Page:")
# #         # st.write(f"Page {best_page+1}")
# #         # # show page's first image if exists
# #         # if len(page_images_bytes[best_page]) > 0:
# #         #     st.image(Image.open(BytesIO(page_images_bytes[best_page][0])), use_column_width=True)

# #         # -------------------------------
# # # UPDATED TEXT QA → LLaMA (Top-3 Page RAG)
# # # -------------------------------
# #         st.info("Detected a TEXT question → Using LLaMA with Top-3 Page Retrieval.")

# #         # 1) Encode question → embedding
# #         q_emb = embed_model.encode(question, convert_to_tensor=True)

# #         # 2) Compare question with all page text embeddings
# #         sims = util.cos_sim(q_emb, page_text_embs)[0]

# #         # 3) Retrieve TOP-3 most relevant pages
# #         TOP_K = 3
# #         top_values, top_indices = sims.topk(TOP_K)
# #         selected_pages = top_indices.tolist()

# #         st.subheader("Model Used:")
# #         st.success("LLaMA (Text Model)")

# #         # 4) Build merged context from best pages
# #         merged_context = ""
# #         for idx in selected_pages:
# #             merged_context += f"\n\n--- Page {idx+1} ---\n{page_texts[idx]}"

# #         # 5) Improved prompt for LLaMA
# #         improved_prompt = f"""
# #         You are an expert PDF assistant. Answer the user's question using ONLY the information from the extracted text below.

# #         If the PDF does not contain the answer, reply exactly:
# #         "The PDF does not contain enough information."

# #         Extracted Text From PDF:
# #         {merged_context}

# #         User Question:
# #         {question}

# #         Provide a clear, accurate and detailed answer.
# #         """

# #         # 6) Ask LLaMA for answer
# #         with st.spinner("LLaMA is analyzing the best pages..."):
# #             text_answer = llm_text_answer(improved_prompt, question)

# #         # 7) Show final answer
# #         st.subheader("Answer:")
# #         st.write(text_answer)

# #         # 8) Show which pages were used
# #         st.subheader("Pages Used For Answering:")
# #         # st.write([p+1 for p in selected_pages])
# #         st.write("Pages used: " + ", ".join([str(p+1) for p in selected_pages]))


# #         # OPTIONAL: show preview image of the top page
# #         best_page = selected_pages[0]
# #         if len(page_images_bytes[best_page]) > 0:
# #             st.image(Image.open(BytesIO(page_images_bytes[best_page][0])), use_column_width=True)
        






# # app_final.py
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

# # Optional CrossEncoder (used for reranking if installed)
# try:
#     from sentence_transformers import CrossEncoder
#     RERANKER_AVAILABLE = True
# except Exception:
#     RERANKER_AVAILABLE = False

# # -------------------- CONFIG --------------------
# # Choose a faster model by default; switch to "qwen2.5vl:7b" if you have a powerful GPU
# VISION_MODEL = "qwen2.5vl:7b"   # "qwen2.5vl:3b" (faster) or "qwen2.5vl:7b" (higher-capacity)
# LLM_MODEL = "llama3.1:8b"
# EMBED_MODEL = "all-MiniLM-L6-v2"

# # How much to zoom when rasterizing a full page (higher -> larger images)
# PAGE_ZOOM = 2.0   # default lowered for speed; increase if tiny labels require it

# # Whether to force Qwen to CPU (set True if you get CUDA errors)
# FORCE_QWEN_CPU = True

# # Reranker model name (if available)
# RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

# # Chunk size for splitting long page text (chars). Tune if needed.
# CHUNK_SIZE = 600

# # -------------------- HELPERS --------------------
# @st.cache_resource(show_spinner=False)
# def load_text_embedder(name: str = EMBED_MODEL):
#     # Load embeddings on CPU to avoid meta-tensor / device issues
#     model = SentenceTransformer(name)
#     try:
#         model.to("cpu")
#     except Exception:
#         # ignore device move if driver fails
#         pass
#     return model

# embed_model = load_text_embedder()

# # optional reranker
# if RERANKER_AVAILABLE:
#     try:
#         reranker = CrossEncoder(RERANKER_MODEL)
#     except Exception:
#         reranker = None
# else:
#     reranker = None

# def pil_to_b64(img: Image.Image, fmt: str = "PNG") -> str:
#     buf = BytesIO()
#     img.save(buf, format=fmt)
#     return base64.b64encode(buf.getvalue()).decode("utf-8")

# def compress_image_bytes(img_bytes: bytes, quality: int = 70) -> bytes:
#     img = Image.open(BytesIO(img_bytes)).convert("RGB")
#     buf = BytesIO()
#     img.save(buf, format="JPEG", quality=quality, optimize=True)
#     return buf.getvalue()

# def qwen_image_answer(image_b64: str, question: str, model: str = VISION_MODEL) -> str:
#     # create model with CPU option if requested (Ollama options)
#     options = {}
#     if FORCE_QWEN_CPU:
#         options["gpu"] = False
#     llm = ChatOllama(model=model, options=options)
#     system = "You are a precise vision assistant. Answer using only the information visible in the supplied image."
#     msg = [{
#         "role": "user",
#         "content": [
#             {"type": "text", "text": system},
#             {"type": "text", "text": question},
#             {"type": "image_url", "image_url": f"data:image/jpeg;base64,{image_b64}"}
#         ]
#     }]
#     resp = llm.invoke(msg)
#     # langchain_ollama returns an object with .content in our previous code -- handle both
#     return getattr(resp, "content", resp)

# def llm_text_answer(context: str, question: str, model: str = LLM_MODEL) -> str:
#     # Keep prompt minimal and RAG-friendly
#     llm = ChatOllama(model=model)
#     prompt = f"{context}\n\nQuestion:\n{question}\n\nAnswer:"
#     resp = llm.invoke(prompt)
#     return getattr(resp, "content", resp)

# def is_image_question(question: str) -> bool:
#     kws = ["figure","image","diagram","photo","picture","pic","chart","graph","scan","draw","label","figure"]
#     return any(k in question.lower() for k in kws)

# def render_page_highres(page, zoom: float = PAGE_ZOOM) -> bytes:
#     mat = fitz.Matrix(zoom, zoom)
#     pix = page.get_pixmap(matrix=mat, alpha=False)
#     return pix.tobytes("png")

# def extract_embedded_images(page, doc, zoom_for_raster: float = PAGE_ZOOM) -> List[Tuple[Image.Image, bytes]]:
#     imgs = []
#     for imginfo in page.get_images(full=True):
#         xref = imginfo[0]
#         pix = fitz.Pixmap(doc, xref)
#         if pix.n < 5:
#             img_bytes = pix.tobytes("png")
#         else:
#             pix2 = fitz.Pixmap(fitz.csRGB, pix)
#             img_bytes = pix2.tobytes("png")
#         pil_img = Image.open(BytesIO(img_bytes)).convert("RGB")
#         imgs.append((pil_img, img_bytes))
#     return imgs

# def chunk_text(text: str, chunk_size: int = CHUNK_SIZE) -> List[str]:
#     if not text:
#         return []
#     # simple chunking, preserves order
#     return [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]

# # -------------------- PDF PREPROCESSING (cached) --------------------
# @st.cache_data(show_spinner=False)
# def preprocess_pdf(pdf_bytes: bytes, do_ocr: bool = True) -> Tuple[List[str], List[List[bytes]], List[List[str]]]:
#     """
#     Returns:
#       page_texts: list[str]
#       page_images_bytes: list[list[bytes]]
#       page_images_ocr: list[list[str]]
#     """
#     doc = fitz.open(stream=pdf_bytes, filetype="pdf")
#     page_texts: List[str] = []
#     page_images_bytes: List[List[bytes]] = []
#     page_images_ocr: List[List[str]] = []

#     for i, page in enumerate(doc):
#         # 1) extract vector text on page
#         txt = page.get_text().strip()

#         # If page text empty and OCR requested → fallback to full-page OCR
#         if (not txt) and do_ocr and shutil.which("tesseract"):
#             try:
#                 raster_bytes = render_page_highres(page, zoom=PAGE_ZOOM)
#                 pil_page = Image.open(BytesIO(raster_bytes)).convert("RGB")
#                 ocr_full = pytesseract.image_to_string(pil_page)
#                 if ocr_full and ocr_full.strip():
#                     txt = ocr_full.strip()
#             except Exception:
#                 # ignore OCR failure
#                 pass

#         page_texts.append(txt)

#         # 2) extract embedded images (if any)
#         embedded = extract_embedded_images(page, doc, zoom_for_raster=PAGE_ZOOM)
#         imgs_bytes = []
#         imgs_ocr = []

#         if embedded:
#             for pil_img, img_bytes in embedded:
#                 imgs_bytes.append(img_bytes)
#                 if do_ocr and shutil.which("tesseract"):
#                     try:
#                         ocr_txt = pytesseract.image_to_string(pil_img)
#                     except Exception:
#                         ocr_txt = ""
#                 else:
#                     ocr_txt = ""
#                 imgs_ocr.append(ocr_txt)
#         else:
#             # fallback: rasterize the whole page at high DPI (so diagrams are captured)
#             try:
#                 raster_bytes = render_page_highres(page, zoom=PAGE_ZOOM)
#                 imgs_bytes.append(raster_bytes)
#                 if do_ocr and shutil.which("tesseract"):
#                     pil_img = Image.open(BytesIO(raster_bytes)).convert("RGB")
#                     try:
#                         ocr_txt = pytesseract.image_to_string(pil_img)
#                     except Exception:
#                         ocr_txt = ""
#                 else:
#                     ocr_txt = ""
#                 imgs_ocr.append(ocr_txt)
#             except Exception:
#                 # if rendering fails, keep empty
#                 pass

#         page_images_bytes.append(imgs_bytes)
#         page_images_ocr.append(imgs_ocr)

#     return page_texts, page_images_bytes, page_images_ocr

# # -------------------- STREAMLIT UI --------------------
# st.set_page_config(layout="wide")
# st.title("📄 Fast Hybrid PDF QA — LLaMA (text) + Qwen-VL (image)")

# uploaded = st.file_uploader("Upload PDF", type=["pdf"])
# if not uploaded:
#     st.info("Upload a PDF that contains the diagram/image you asked about.")
#     st.stop()

# # OCR toggle
# default_ocr = shutil.which("tesseract") is not None
# ocr_toggle = st.checkbox("Enable OCR during preprocessing (helps find images by text)", value=default_ocr,
#                          help="If you enable and Tesseract is installed, the app will run OCR on images and rasterized pages at preprocess time. This improves matching but will be slower.")

# # Model info in UI
# st.markdown(f"**Text model:** `{LLM_MODEL}`  — **Image model:** `{VISION_MODEL}` (CPU forced: {FORCE_QWEN_CPU})")

# with st.spinner("Preprocessing PDF (this runs once and is cached)..."):
#     pdf_bytes = uploaded.getvalue()
#     page_texts, page_images_bytes, page_images_ocr = preprocess_pdf(pdf_bytes, do_ocr=ocr_toggle)
# st.success("Preprocessing finished.")

# # quick summary
# num_pages = len(page_texts)
# num_images_per_page = [len(x) for x in page_images_bytes]
# st.write(f"Pages: {num_pages} — images per page: {num_images_per_page}")

# # Build flattened image lists for image retrieval
# flat_image_bytes: List[bytes] = []
# flat_image_ocr: List[str] = []
# flat_index_to_page: List[Tuple[int,int]] = []  # map flat image idx -> (page_idx, image_idx_in_page)

# for p_idx, imgs in enumerate(page_images_bytes):
#     for img_idx, img_bytes in enumerate(imgs):
#         flat_index_to_page.append((p_idx, img_idx))
#         flat_image_bytes.append(img_bytes)
#         # OCR text present?
#         ocr_text = ""
#         if p_idx < len(page_images_ocr) and img_idx < len(page_images_ocr[p_idx]):
#             ocr_text = page_images_ocr[p_idx][img_idx]
#         flat_image_ocr.append(ocr_text if ocr_text is not None else "")

# # Precompute embeddings for page texts (cached)
# @st.cache_data(show_spinner=False)
# def embed_text_list(texts: Tuple[str]):
#     return embed_model.encode(list(texts), convert_to_tensor=True)

# page_texts_tuple = tuple(page_texts)
# page_text_embs = embed_text_list(page_texts_tuple)

# # Precompute embeddings for image OCR texts if any exist
# flat_image_ocr_tuple = tuple(flat_image_ocr)
# if any(t.strip() for t in flat_image_ocr):
#     @st.cache_data(show_spinner=False)
#     def embed_image_ocr_list(texts: Tuple[str]):
#         return embed_model.encode(list(texts), convert_to_tensor=True)
#     image_ocr_embs = embed_image_ocr_list(flat_image_ocr_tuple)
# else:
#     image_ocr_embs = None

# # -------------------- QUERY & ANSWERING --------------------
# question = st.text_input("Ask your question about the PDF or an image in it:")

# if st.button("Answer"):
#     if not question or not question.strip():
#         st.warning("Please type a question.")
#         st.stop()

#     # IMAGE QUESTION PATH (unchanged logic but safely optimized)
#     if is_image_question(question):
#         st.info("Detected an image-related question → using image pipeline (Qwen-VL).")

#         chosen_flat_idx: Optional[int] = None

#         # 1) If image OCR embeddings exist, use them to find best image
#         if image_ocr_embs is not None:
#             q_emb = embed_model.encode(question, convert_to_tensor=True)
#             sims = util.cos_sim(q_emb, image_ocr_embs)[0]
#             if sims.shape[0] > 0:
#                 best_idx = int(sims.topk(1).indices.item())
#                 best_val = float(sims.topk(1).values.item())
#                 # threshold fallback if no good match
#                 if best_val >= 0.03:
#                     chosen_flat_idx = best_idx

#         # 2) Fallback: match question to page texts, choose first image on that page
#         if chosen_flat_idx is None:
#             q_emb = embed_model.encode(question, convert_to_tensor=True)
#             page_sims = util.cos_sim(q_emb, page_text_embs)[0]
#             best_page_idx = int(page_sims.topk(1).indices.item())
#             # choose first image on that page
#             if len(page_images_bytes[best_page_idx]) > 0:
#                 chosen_flat_idx = None
#                 for flat_idx, (p, img_idx) in enumerate(flat_index_to_page):
#                     if p == best_page_idx and img_idx == 0:
#                         chosen_flat_idx = flat_idx
#                         break
#                 if chosen_flat_idx is None:
#                     st.error("No image found on the most relevant page.")
#                     st.stop()
#             else:
#                 st.error("Could not find a suitable image for the question.")
#                 st.stop()

#         # Now chosen_flat_idx is guaranteed
#         page_idx, img_idx_in_page = flat_index_to_page[chosen_flat_idx]
#         chosen_img_bytes = flat_image_bytes[chosen_flat_idx]

#         # compress before sending (faster)
#         compressed = compress_image_bytes(chosen_img_bytes, quality=70)
#         chosen_img_b64 = base64.b64encode(compressed).decode("utf-8")

#         st.subheader("Model Used:")
#         st.success(f"Qwen-VL ({VISION_MODEL})")

#         # optionally show OCR text for selected image
#         selected_ocr_text = flat_image_ocr[chosen_flat_idx].strip()
#         if selected_ocr_text:
#             st.markdown("**OCR (selected image):**")
#             st.text(selected_ocr_text)

#         with st.spinner("Qwen is analyzing the selected image..."):
#             qwen_answer = qwen_image_answer(chosen_img_b64, question, model=VISION_MODEL)

#         st.subheader("Answer (from selected image):")
#         st.write(qwen_answer)

#         st.subheader(f"Selected image — page {page_idx+1}, image #{img_idx_in_page+1}:")
#         st.image(Image.open(BytesIO(chosen_img_bytes)), use_column_width=True)

#     # TEXT QUESTION PATH (improved Top-3 RAG)
# #     else:
# #         st.info("Detected a TEXT question → using LLaMA Top-3 Text RAG (improved).")

# #         # 1) Embed question
# #         q_emb = embed_model.encode(question, convert_to_tensor=True)
# #         sims = util.cos_sim(q_emb, page_text_embs)[0]

# #         # 2) Retrieve initial top candidates (bigger pool for reranker)
# #         INITIAL_K = min(10, sims.shape[0])
# #         if INITIAL_K <= 0:
# #             st.error("No pages found in document.")
# #             st.stop()
# #         _, initial_indices = sims.topk(INITIAL_K)
# #         initial_pages = initial_indices.tolist()

# #         # 3) Optional: rerank with CrossEncoder for higher accuracy
# #         if reranker is not None:
# #             candidate_pairs = [(question, page_texts[i]) for i in initial_pages]
# #             try:
# #                 rerank_scores = reranker.predict(candidate_pairs)
# #                 ranked = sorted(zip(initial_pages, rerank_scores), key=lambda x: x[1], reverse=True)
# #                 selected_pages = [p for p, s in ranked[:3]]
# #             except Exception:
# #                 # fallback to embedding-based selection
# #                 top_vals, top_inds = sims.topk(min(3, sims.shape[0]))
# #                 selected_pages = top_inds.tolist()
# #         else:
# #             # no reranker available → choose top-3 by cosine
# #             top_vals, top_inds = sims.topk(min(3, sims.shape[0]))
# #             selected_pages = top_inds.tolist()

# #         st.subheader("Model Used:")
# #         st.success(f"LLaMA ({LLM_MODEL})")

# #         # 4) Build merged context with chunking & OCR fallback for empty pages
# #         merged_context_parts: List[str] = []
# #         # we need doc object for page-level OCR fallback if required: re-open doc
# #         doc = fitz.open(stream=pdf_bytes, filetype="pdf")

# #         for idx in selected_pages:
# #             txt = page_texts[idx] if idx < len(page_texts) else ""
# #             # If empty, full-page OCR fallback (try lower zoom for speed)
# #             if (not txt.strip()) and shutil.which("tesseract"):
# #                 try:
# #                     raster_bytes = render_page_highres(doc[idx], zoom=PAGE_ZOOM)
# #                     pil_page = Image.open(BytesIO(raster_bytes)).convert("RGB")
# #                     ocr_full = pytesseract.image_to_string(pil_page)
# #                     if ocr_full and ocr_full.strip():
# #                         txt = ocr_full.strip()
# #                 except Exception:
# #                     pass

# #             # chunk the page text to avoid prompt truncation
# #             chunks = chunk_text(txt, chunk_size=CHUNK_SIZE)
# #             if not chunks:
# #                 # if page has no text at all, skip adding huge empty text
# #                 continue
# #             for c in chunks:
# #                 merged_context_parts.append(f"--- Page {idx+1} ---\n{c}")

# #         if not merged_context_parts:
# #             st.error("No textual content found in the selected pages to answer the question.")
# #             st.stop()

# #         merged_context = "\n\n".join(merged_context_parts)

# #         # 5) Minimal prompt (RAG-friendly)
# #         prompt = f"""
# # Use ONLY the text below as context.
# # If the answer is not found, reply exactly: "The PDF does not contain enough information."

# # Context:
# # {merged_context}

# # Question:
# # {question}

# # Answer:
# # """

# #         with st.spinner("LLaMA is generating answer using top pages..."):
# #             text_answer = llm_text_answer(prompt, question, model=LLM_MODEL)

# #         st.subheader("Answer (from text):")
# #         st.write(text_answer)

# #         st.subheader("Pages used for answering:")
# #         # avoid streamlit thinking list is dataframe (pyarrow issue) — print as string
# #         st.write("Pages used: " + ", ".join([str(p+1) for p in selected_pages]))

# #         # preview top page image if present
# #         best_page = selected_pages[0]
# #         if len(page_images_bytes[best_page]) > 0:
# #             st.image(Image.open(BytesIO(page_images_bytes[best_page][0])), use_column_width=True)




# =====================================================
# app_final.py — Stable Hybrid PDF QA
# LLaMA for Text + Qwen-VL for Image-based Questions
# =====================================================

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
    llm = ChatOllama(model=VISION_MODEL, options=options)
    msg = [{
        "role": "user",
        "content": [
            {"type": "text", "text": question},
            {"type": "image_url", "image_url": f"data:image/png;base64,{img_b64}"}
        ]
    }]
    return llm.invoke(msg).content

def text_llm_answer(context, question):
    llm = ChatOllama(model=LLM_MODEL)
    prompt = f"Context:\n{context}\n\nQuestion: {question}\nAnswer:"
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

        st.subheader("Answer:")
        st.write(ans)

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

        st.subheader("Answer:")
        st.write(ans)

        st.caption("Pages used: " + ", ".join(str(i+1) for i in selected))
