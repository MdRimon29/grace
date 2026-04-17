from fastapi import APIRouter, Form, HTTPException, UploadFile, File
from fastapi.responses import Response
from services.gemini import generate, build_image_part, make_output_filename
from instruction import INSTRUCTION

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
    prompt: str = Form(..., description="Brand name, style, colors, concept"),
    reference_image: UploadFile = File(None, description="Optional style/brand reference"),
):
    try:
        contents = [prompt]
        if reference_image:
            ref_bytes = await reference_image.read()
            contents.append(build_image_part(ref_bytes, reference_image.content_type))

        images = await generate(contents, LOGO_SYSTEM, aspect_ratio="1:1", temperature=0.6, filename=make_output_filename(reference_image.filename if reference_image else "logo.png"))
        if not images:
            raise HTTPException(500, "No logo generated")
        
        output_name = make_output_filename(reference_image.filename if reference_image else "logo.png")
        return Response(
            content=images[0],
            media_type="image/png",
            headers={"Content-Disposition": f"attachment; filename={output_name}"}
        )
        #return Response(content=images[0], media_type="image/png")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))