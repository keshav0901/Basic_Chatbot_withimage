# ######onlyyy forrrr immmaaaggesssss

import base64
import streamlit as st
from langchain_ollama import ChatOllama


VISION_MODEL = "qwen2.5vl:7b"   # Vision model


# -------------------------------
# Convert image → Base64
# -------------------------------
def encode_image(image_file):
    return base64.b64encode(image_file.read()).decode("utf-8")


# ---------------------------------------
# Ask Qwen Vision model about an image
# ---------------------------------------
def ask_image_question(image_b64, question):
    llm = ChatOllama(
        model=VISION_MODEL,
        temperature=0.1
    )

    system_prompt = """
You are a Vision AI.
Extract all visible text, labels, numbers, arrows and explain the diagram.
Answer ONLY using the information from this image.
If the user says “figure 1”, assume it refers to this image.
"""

    # Qwen 2.5 VL expects this format:
    message = {
        "role": "user",
        "content": [
            {"type": "text", "text": system_prompt},
            {"type": "text", "text": question},
            {
                "type": "image_url",
                "image_url": f"data:image/jpeg;base64,{image_b64}"
            }
        ]
    }

    result = llm.invoke([message])
    return result.content


# ---------------------------------------
# STREAMLIT UI – Vision-only Chat
# ---------------------------------------
st.title("🖼️ Vision-Only Q&A (Qwen2.5-VL)")

uploaded_img = st.file_uploader("Upload an image", type=["jpg", "jpeg", "png"])

if uploaded_img:
    # SHOW IMAGE
    st.image(uploaded_img, caption="Uploaded Image", use_container_width=True)

    # Base64 encode
    img_b64 = encode_image(uploaded_img)

    question = st.text_input("Ask something about this image:")

    if st.button("Ask"):
        with st.spinner("Analyzing image…"):
            answer = ask_image_question(img_b64, question)

        st.subheader("🧠 Answer:")
        st.write(answer)

        st.subheader("📌 Image Used:")
        st.image(uploaded_img, use_container_width=True)



# # import base64
# # import streamlit as st
# # from pdf2image import convert_from_bytes
# # from langchain_ollama import ChatOllama

# # VISION_MODEL = "qwen2.5vl:7b"

# # # ---------------------------------------
# # # Poppler path (IMPORTANT FOR WINDOWS)
# # # ---------------------------------------
# # POPLER_PATH = r"C:\Users\user\Downloads\Release-25.11.0-0 (1)\poppler-25.11.0\Library\bin"


# # # -------------------------------
# # # Convert image file → Base64
# # # -------------------------------
# # def encode_image_file(img):
# #     return base64.b64encode(img).decode("utf-8")


# # # ---------------------------------------
# # # Ask Qwen Vision model
# # # ---------------------------------------
# # def ask_image_question(image_b64, question):
# #     llm = ChatOllama(model=VISION_MODEL, temperature=0.1)

# #     system_prompt = """
# # You are a Vision AI.
# # Extract all visible text, labels, numbers, arrows and explain the diagram.
# # Answer ONLY using information from this image.
# # If the user says “figure 1”, assume it refers to this image.
# # """

# #     message = {
# #         "role": "user",
# #         "content": [
# #             {"type": "text", "text": system_prompt},
# #             {"type": "text", "text": question},
# #             {
# #                 "type": "image_url",
# #                 "image_url": f"data:image/jpeg;base64,{image_b64}"
# #             }
# #         ]
# #     }

# #     result = llm.invoke([message])
# #     return result.content


# # # -----------------------------------------------------------------
# # # STREAMLIT UI — PDF with image-only content (works with poppler)
# # # -----------------------------------------------------------------
# # st.title("📘 Image-based PDF Question Answering (Qwen2.5-VL)")

# # uploaded_pdf = st.file_uploader("Upload a PDF containing images/diagrams", type=["pdf"])

# # if uploaded_pdf:
# #     st.info("📄 PDF uploaded. Extracting pages as images...")

# #     # Convert PDF → List of image objects
# #     try:
# #         pages = convert_from_bytes(
# #             uploaded_pdf.read(),
# #             fmt="png",
# #             dpi=200,
# #             poppler_path=POPLER_PATH
# #         )
# #     except Exception as e:
# #         st.error(f"PDF conversion failed: {str(e)}")
# #         st.stop()

# #     st.success(f"Extracted {len(pages)} image pages.")
# #     st.write("---")

# #     # Convert pages to base64 and store
# #     page_images_b64 = []
# #     for idx, page in enumerate(pages):
# #         st.image(page, caption=f"Page {idx+1}", use_container_width=True)

# #         img_bytes = page.tobytes("raw", "RGB")
# #         img_b64 = encode_image_file(page.convert("RGB").tobytes())
# #         page_images_b64.append((page, img_b64))

# #     st.write("---")
# #     question = st.text_input("Ask a question about any figure/page in the PDF:")

# #     if st.button("Ask Question"):
# #         if not question.strip():
# #             st.error("Please enter a question.")
# #             st.stop()

# #         with st.spinner("Analyzing images using Qwen2.5-VL…"):

# #             final_answer = ""
# #             used_page = None

# #             # Ask Qwen about each extracted image
# #             for idx, (page_img, img_b64) in enumerate(page_images_b64):
# #                 ans = ask_image_question(img_b64, question)

# #                 # If some meaningful answer is found
# #                 if ans and "I cannot" not in ans:
# #                     final_answer = ans
# #                     used_page = idx + 1
# #                     break

# #         if final_answer:
# #             st.subheader("🧠 Answer:")
# #             st.write(final_answer)

# #             if used_page:
# #                 st.subheader(f"📌 Image Used (Page {used_page}):")
# #                 st.image(pages[used_page - 1], use_container_width=True)
# #         else:
# #             st.warning("No relevant answer found in any PDF images.")



# import streamlit as st
# from pdf2image import convert_from_bytes
# import base64
# from io import BytesIO
# from PIL import Image
# import fitz  # PyMuPDF
# from langchain_ollama import ChatOllama
# import json

# VISION_MODEL = "qwen2.5vl:7b"
# POPLER_PATH = r"C:\Users\user\Downloads\Release-25.11.0-0 (1)\poppler-25.11.0\Library\bin"


# def pil_to_b64(img: Image.Image):
#     buf = BytesIO()
#     img.save(buf, format="PNG")
#     return base64.b64encode(buf.getvalue()).decode("utf-8")


# def vision_caption(image_b64: str):
#     """Generate a caption for each image so we can decide relevance."""
#     llm = ChatOllama(model=VISION_MODEL, temperature=0.1)

#     msg = [{
#         "role": "user",
#         "content": [
#             {"type": "text", "text": "Describe this image briefly in one sentence."},
#             {"type": "image_url", "image_url": f"data:image/png;base64,{image_b64}"}
#         ]
#     }]

#     resp = llm.invoke(msg)
#     return resp.content.strip()


# def ask_vision_question(image_b64: str, question: str):
#     llm = ChatOllama(model=VISION_MODEL)

#     msg = [{
#         "role": "user",
#         "content": [
#             {"type": "text", "text": "Answer ONLY using details visible in this image."},
#             {"type": "text", "text": "Question: " + question},
#             {"type": "image_url", "image_url": f"data:image/png;base64,{image_b64}"}
#         ]
#     }]

#     resp = llm.invoke(msg)
#     return resp.content


# st.title("📄 Vision-based PDF QA — Auto-detect Scanned Pages (Qwen2.5-VL)")

# uploaded_pdf = st.file_uploader("Upload PDF", type=["pdf"])

# if not uploaded_pdf:
#     st.stop()

# # Extract text normally
# doc = fitz.open(stream=uploaded_pdf.read(), filetype="pdf")

# image_pages = []
# image_b64_list = []
# captions = []

# st.info("Processing PDF...")

# pdf_bytes = uploaded_pdf.getvalue()

# # Convert once (if needed)
# try:
#     converted_images = convert_from_bytes(pdf_bytes, dpi=200, fmt="png", poppler_path=POPLER_PATH)
# except:
#     st.error("Poppler conversion failed. Check poppler_path.")
#     st.stop()

# img_index = 0

# for i, page in enumerate(doc):
#     text = page.get_text().strip()

#     if len(text) < 20:  # scanned or image-only page
#         img = converted_images[i]
#         b64 = pil_to_b64(img)

#         image_pages.append(img)
#         image_b64_list.append(b64)

#         with st.spinner(f"Captioning image page {i+1}..."):
#             cap = vision_caption(b64)

#         captions.append(cap)

# st.success(f"Detected {len(image_pages)} scanned/image pages.")

# question = st.text_input("Ask ANY question:")

# if st.button("Answer"):
#     if not question:
#         st.warning("Enter a question first.")
#         st.stop()

#     if len(image_pages) == 0:
#         st.error("No scanned pages found.")
#         st.stop()

#     # Find most relevant image using simple keyword scoring
#     best_index = 0
#     best_score = -1

#     for idx, cap in enumerate(captions):
#         score = sum(1 for word in question.lower().split() if word in cap.lower())
#         if score > best_score:
#             best_score = score
#             best_index = idx

#     chosen_image = image_b64_list[best_index]

#     with st.spinner("Qwen answering from the relevant image…"):
#         answer = ask_vision_question(chosen_image, question)

#     st.subheader("🧠 Answer:")
#     st.write(answer)

#     st.subheader("📌 Image Used:")
#     st.image(image_pages[best_index], use_container_width=True)


