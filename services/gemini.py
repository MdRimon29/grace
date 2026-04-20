from google import genai
from google.genai import types
from config import settings
import io
from PIL import Image
import os
import asyncio
from functools import partial


client = genai.Client(api_key=settings.GEMINI_API_KEY)


OUTPUT_DIR = "artifacts"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def build_image_part(raw: bytes, mime: str) -> types.Part:
    return types.Part.from_bytes(data=raw, mime_type=mime)



def make_output_filename(original_filename: str) -> str:
    name, ext = os.path.splitext(original_filename)
    return f"{name}_gemini{ext}" if ext else f"{name}_gemini.png"


import asyncio
from functools import partial

async def generate(
    contents: list,
    system_instruction: str,
    aspect_ratio: str = "1:1",
    temperature: float = 0.4,
    filename: str = "output.png"
) -> list[bytes]:
    """Returns list of PNG image bytes from response."""
    
    loop = asyncio.get_running_loop()
    
    def _sync_call():
        return client.models.generate_content(
            model="gemini-2.5-flash-image", 
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_modalities=["Text", "Image"],
                image_config=types.ImageConfig(aspect_ratio=aspect_ratio),
                temperature=temperature,
                max_output_tokens=4096,
            ),
        )
    
    response = await loop.run_in_executor(None, _sync_call)
    
    images = []
    for i, part in enumerate(response.candidates[0].content.parts):
        if hasattr(part, "inline_data") and part.inline_data:
            pil = Image.open(io.BytesIO(part.inline_data.data))
            buf = io.BytesIO()
            pil.save(buf, format="PNG")
            img_bytes = buf.getvalue()
            images.append(img_bytes)

            save_name = filename if i == 0 else f"{os.path.splitext(filename)[0]}_{i}.png"
            save_path = os.path.join(OUTPUT_DIR, save_name)
            with open(save_path, "wb") as f:
                f.write(img_bytes)

    return images, filename




# async def generate(
#     contents: list,
#     system_instruction: str,
#     aspect_ratio: str = "1:1",
#     temperature: float = 0.4,
#     filename: str = "output.png"
# ) -> list[bytes]:
#     """Returns list of PNG image bytes from response."""
#     response = client.models.generate_content(
#         model="gemini-2.5-flash-image",
#         contents=contents,
#         config=types.GenerateContentConfig(
#             system_instruction=system_instruction,
#             response_modalities=["Text", "Image"],
#             image_config=types.ImageConfig(aspect_ratio=aspect_ratio),
#             temperature=temperature,
#             max_output_tokens=4096,
#         ),
#     )
#     images = []
#     for i, part in enumerate(response.candidates[0].content.parts):
#         if hasattr(part, "inline_data") and part.inline_data:
#             pil = Image.open(io.BytesIO(part.inline_data.data))
#             buf = io.BytesIO()
#             pil.save(buf, format="PNG")

#             img_bytes = buf.getvalue()
#             images.append(img_bytes)

#             # ---- save to artifacts/ ----
#             save_name = filename if i == 0 else f"{os.path.splitext(filename)[0]}_{i}.png"
#             save_path = os.path.join(OUTPUT_DIR, save_name)

#             with open(save_path, "wb") as f:
#                 f.write(img_bytes)
#             # with open(os.path.join(OUTPUT_DIR, save_name), "wb") as f:
#             #     f.write(img_bytes)
#     return images, filename
