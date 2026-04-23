from fastapi import APIRouter, Form, HTTPException, UploadFile, File
from fastapi.responses import Response
from services.gemini import generate, build_image_part, make_output_filename
from instruction import INSTRUCTION
from fastapi import Request
import traceback

router = APIRouter(prefix="/logo", tags=["logo"])

LOGO_SYSTEM = INSTRUCTION + """
Additional logo rules:
- Output must be a clean logo on transparent or solid background.
- No extra decorative elements unless specified.
- Ensure scalable, bold, and commercially usable design.
- Respect brand colors/fonts if provided.
"""



@router.post("/generate", summary="Generate a logo from text + optional reference")
async def generate_logo(
    request: Request,
    prompt: str = Form(...),
    reference_image: UploadFile = File(None),
):
    try:
        contents = [prompt]

        if reference_image:
            ref_bytes = await reference_image.read()
            contents.append(build_image_part(ref_bytes, reference_image.content_type))

        images, filename = await generate(
            contents,
            LOGO_SYSTEM,
            aspect_ratio="1:1",
            temperature=0.6,
            filename=make_output_filename(
                reference_image.filename if reference_image else "logo.png"
            )
        )


        if not images:
            raise HTTPException(500, "No logo generated")

        base_url = str(request.base_url)
        return {
            "image_url": f"{base_url}images/{filename}"
        }
        # return {
        #     "image_url": f"http://localhost:8000/images/{filename}"
        # }

    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(500, str(e))




#------------------ If need to stored locally ----------------------

# @router.post("/generate", summary="Generate a logo from text + optional reference")
# async def generate_logo(
#     prompt: str = Form(..., description="Brand name, style, colors, concept"),
#     reference_image: UploadFile = File(None, description="Optional style/brand reference"),
# ):
#     try:
#         contents = [prompt]
#         if reference_image:
#             ref_bytes = await reference_image.read()
#             contents.append(build_image_part(ref_bytes, reference_image.content_type))

#         images = await generate(contents, LOGO_SYSTEM, aspect_ratio="1:1", temperature=0.6, filename=make_output_filename(reference_image.filename if reference_image else "logo.png"))
#         if not images:
#             raise HTTPException(500, "No logo generated")
        
#         output_name = make_output_filename(reference_image.filename if reference_image else "logo.png")
#         return Response(
#             content=images[0],
#             media_type="image/png",
#             headers={"Content-Disposition": f"attachment; filename={output_name}"}
#         )
#         #return Response(content=images[0], media_type="image/png")

#     except HTTPException:
#         raise
#     except Exception as e:
#         raise HTTPException(500, str(e))
    





#----------------- OPEN AI ------------------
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