import os
import io
from io import BytesIO
from typing import Optional
import uuid
from PIL import Image
from google import genai
from google.genai import types
from dotenv import load_dotenv
from schema import prompt_base
from instruction import INSTRUCTION
from fastapi import FastAPI,File, UploadFile, Form, APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
import openai
import base64
load_dotenv()
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

origins = [
    "http://localhost:3000",   # frontend dev server
    "http://127.0.0.1:3000",
    # add production frontend URL here later
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,          # DO NOT use "*" in production
    allow_credentials=True,
    allow_methods=["*"],            # or ["GET", "POST"]
    allow_headers=["*"],
)

# openai.api_key = os.getenv("OPENAI_API_KEY")

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

client = genai.Client(
    api_key=GOOGLE_API_KEY
)



@app.post("/")
async def design(
    prompt: str = Form(...),
    image: UploadFile = File(...)
):
    # Validate file type
    try:
        # Read & parse image
        read_file = await image.read()
        input_image = Image.open(io.BytesIO(read_file)).convert("RGB")

        response = client.models.generate_content(
            model="gemini-3-pro-image-preview",
            contents=[prompt, input_image],
            config=types.GenerateContentConfig(
                system_instruction=INSTRUCTION,
                response_modalities=["Text", "Image"],
                image_config=types.ImageConfig(aspect_ratio="1:1"),
            ),
        )

        # Safely extract image
        for candidate in response.candidates or []:
            for part in candidate.content.parts:
                if part.inline_data is not None:
                    # generated_image = part.as_image()

                    # buffer = BytesIO()
                    # generated_image.save(buffer, "PNG")
                    # buffer.seek(0)
                    image_bytes = part.inline_data.data
                    pil_image = Image.open(io.BytesIO(image_bytes))

                    buffer = BytesIO()
                    pil_image.save(buffer, format="PNG")
                    buffer.seek(0)

        raise HTTPException(status_code=500, detail="No image generated")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    



# async def design(prompt:str = Form(...),image:UploadFile =File(...)
#                  ):
#     read_file = await image.read()
#     image = Image.open(io.BytesIO(read_file)).convert("RGB")
#     response = client.models.generate_content(
#         model="gemini-3-pro-image-preview",  
#         contents=[prompt, image],
#         config=types.GenerateContentConfig(
#             system_instruction=INSTRUCTION,
#             response_modalities=['Text', 'Image'], 
#             image_config=types.ImageConfig(
#                     aspect_ratio="1:1"
#                 )
#         )
#     )

#     for part in response.candidates[0].content.parts:
#         if part.text is not None:
#             print(part.text)
#         elif part.inline_data is not None:
#             image = part.as_image()
#             image.save("images/gen_image.jpg")

# ======================





OUTPUT_DIR = "images"
os.makedirs(OUTPUT_DIR, exist_ok=True)


client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

@app.post("/test")
async def test(
    prompt: str = Form(...),
    base_image: UploadFile = File(...),
    reference_logo: Optional[UploadFile] = File(None),
    
):
    try:
        base_bytes = await base_image.read()
        if reference_logo is not None:
            ref_bytes = await reference_logo.read()

        try:
            Image.open(io.BytesIO(base_bytes)).convert("RGB")
            if reference_logo is not None:
                Image.open(io.BytesIO(ref_bytes))
        except Exception:
            raise HTTPException(400, detail="One or both uploaded files are not valid images")

        contents = [
            prompt.strip(),
            types.Part.from_bytes(data=base_bytes, mime_type=base_image.content_type),
        ]
        if reference_logo is not None:
            contents.append(types.Part.from_bytes(data=ref_bytes, mime_type=reference_logo.content_type))

        response = client.models.generate_content(
            model="gemini-2.5-flash-image",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=INSTRUCTION,
                response_modalities=["Text", "Image"],
                image_config=types.ImageConfig(aspect_ratio="16:9"),
                temperature=0.4,
                max_output_tokens=2048
            )
        )

        text_parts = []

        for part in response.candidates[0].content.parts:
            if part.text:
                text_parts.append(part.text.strip())

            elif hasattr(part, "inline_data") and part.inline_data:
                try:
                    img_bytes = part.inline_data.data
                    pil_image = Image.open(io.BytesIO(img_bytes))

            
                    save_path = os.path.join(OUTPUT_DIR, "gen_image_gemini2.png")
                    pil_image.save(save_path, format="PNG")

                    print(f"Image saved to: {save_path}")

                except Exception as e:
                    print(f"Failed to save generated image")

        return "Image generated successfully"
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


# to see the available models 
# for m in client.models.list():
#     print(m.name)



# response = client.models.generate_content(
#     model="gemini-2.0-flash",
#     contents="Say hello"
# )
# print(response)



# from fastapi import FastAPI, File, Form, HTTPException, UploadFile
# from PIL import Image
# import io, base64, os
# from openai import OpenAI

# app = FastAPI()
# client = OpenAI()

# @app.post("/")
# async def design(prompt: str = Form(...), image: UploadFile = File(...)):
#     try:
#         read_file = await image.read()

#         # Keep as PNG for edit input
#         pil_image = Image.open(io.BytesIO(read_file)).convert("RGBA")
#         png_buffer = io.BytesIO()
#         pil_image.save(png_buffer, format="PNG")
#         png_buffer.seek(0)

#         response = client.images.edit(
#             model="gpt-image-1.5",
#             image=("image.png", png_buffer, "image/png"),
#             prompt=prompt,
#             size="1024x1024"
#         )

#         image_b64 = response.data[0].b64_json
#         img_bytes = base64.b64decode(image_b64)

#         os.makedirs("images", exist_ok=True)
#         with open("images/gen_image.png", "wb") as f:
#             f.write(img_bytes)

#         return {"message": "Image generated successfully"}

#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")