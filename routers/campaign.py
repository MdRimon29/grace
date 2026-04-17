# from fastapi import APIRouter, Form, HTTPException, UploadFile, File
# from fastapi.responses import StreamingResponse
# from services.gemini import generate, build_image_part
# from instruction import INSTRUCTION
# import asyncio, io, zipfile

# router = APIRouter(prefix="/campaign", tags=["campaign"])

# CAMPAIGN_SYSTEM = INSTRUCTION + """
# Additional campaign rules:
# - Each image must feel part of a cohesive visual series.
# - Maintain consistent brand colors, typography style, and composition grid.
# - Instagram format: square (1:1) unless specified.
# - Vary layout and focal point per image to avoid repetition.
# """

# async def _generate_one(prompt: str, contents_base: list, index: int) -> tuple[int, bytes | None]:
#     variation_prompt = f"{prompt} | Variation {index+1} of 30. Unique layout, same brand style."
#     contents = [variation_prompt] + contents_base[1:]  # swap prompt, keep images
#     try:
#         images = await generate(contents, CAMPAIGN_SYSTEM, aspect_ratio="1:1", temperature=0.7)
#         return index, images[0] if images else None
#     except Exception:
#         return index, None

# @router.post("/generate", summary="Generate 30 Instagram campaign images (returns ZIP)")
# async def generate_campaign(
#     prompt: str = Form(..., description="Campaign brief, brand, theme, copy direction"),
#     brand_image: UploadFile = File(None, description="Optional brand/product reference"),
#     count: int = Form(30, ge=1, le=30),
# ):
#     """
#     Generates `count` (default 30) campaign images concurrently.
#     Returns a ZIP file containing all PNGs.
#     """
#     try:
#         contents_base = [prompt]
#         if brand_image:
#             brand_bytes = await brand_image.read()
#             contents_base.append(build_image_part(brand_bytes, brand_image.content_type))

#         # Batch concurrently — Gemini has rate limits, chunk into groups of 5
#         BATCH = 5
#         results: list[tuple[int, bytes | None]] = []
#         for start in range(0, count, BATCH):
#             batch_indices = range(start, min(start + BATCH, count))
#             batch = await asyncio.gather(*[
#                 _generate_one(prompt, contents_base, i) for i in batch_indices
#             ])
#             results.extend(batch)
#             if start + BATCH < count:
#                 await asyncio.sleep(1)  # gentle rate-limit buffer

#         # Build ZIP
#         zip_buf = io.BytesIO()
#         with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
#             for idx, img_bytes in sorted(results):
#                 if img_bytes:
#                     zf.writestr(f"campaign_{idx+1:02d}.png", img_bytes)
#         zip_buf.seek(0)

#         return StreamingResponse(
#             zip_buf,
#             media_type="application/zip",
#             headers={"Content-Disposition": "attachment; filename=campaign.zip"},
#         )

#     except HTTPException:
#         raise
#     except Exception as e:
#         raise HTTPException(500, str(e))



from fastapi import APIRouter, Form, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from services.gemini import generate, build_image_part
from instruction import INSTRUCTION
import asyncio, io, zipfile, os

router = APIRouter(prefix="/campaign", tags=["campaign"])

CAMPAIGN_SYSTEM = INSTRUCTION + """
Additional campaign rules:
- Each image must feel part of a cohesive visual series.
- Maintain consistent brand colors, typography style, and composition grid.
- Instagram format: square (1:1) unless specified.
- Vary layout and focal point per image to avoid repetition.
"""

async def _generate_one(
    prompt: str,
    contents_base: list,
    index: int,
    brand_name: str          # <-- added
) -> tuple[int, bytes | None]:
    variation_prompt = f"{prompt} | Variation {index+1} of 30. Unique layout, same brand style."
    contents = [variation_prompt] + contents_base[1:]
    try:
        images = await generate(
            contents,
            CAMPAIGN_SYSTEM,
            aspect_ratio="1:1",
            temperature=0.7,
            filename=f"{brand_name}_gemini_{index+1:02d}.png"   # <-- fixed, no extra )
        )
        return index, images[0] if images else None
    except Exception:
        return index, None


@router.post("/generate", summary="Generate Instagram campaign images (returns ZIP)")
async def generate_campaign(
    prompt: str = Form(...),
    brand_image: UploadFile = File(None),
    count: int = Form(30, ge=1, le=30),
):
    try:
        contents_base = [prompt]
        brand_name = os.path.splitext(brand_image.filename)[0] if brand_image else "campaign"  # <-- moved up

        if brand_image:
            brand_bytes = await brand_image.read()
            contents_base.append(build_image_part(brand_bytes, brand_image.content_type))

        BATCH = 5
        results: list[tuple[int, bytes | None]] = []
        for start in range(0, count, BATCH):
            batch_indices = range(start, min(start + BATCH, count))
            batch = await asyncio.gather(*[
                _generate_one(prompt, contents_base, i, brand_name)  # <-- pass brand_name
                for i in batch_indices
            ])
            results.extend(batch)
            if start + BATCH < count:
                await asyncio.sleep(1)

        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for idx, img_bytes in sorted(results):
                if img_bytes:
                    zf.writestr(f"{brand_name}_gemini_{idx+1:02d}.png", img_bytes)
        zip_buf.seek(0)

        return StreamingResponse(
            zip_buf,
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename={brand_name}_gemini.zip"}
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))