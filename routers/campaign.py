from fastapi import APIRouter, Form, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from services.gemini import generate, build_image_part
from instruction import INSTRUCTION
import asyncio, io, zipfile, os
from fastapi import Request
import traceback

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
    brand_name: str          
) -> tuple[int, bytes | None]:
    variation_prompt = f"{prompt} | Variation {index+1} of 30. Unique layout, same brand style."
    contents = [variation_prompt] + contents_base[1:]
    try:
        images = await generate(
            contents,
            CAMPAIGN_SYSTEM,
            aspect_ratio="1:1",
            temperature=0.7,
            filename=f"{brand_name}_gemini_{index+1:02d}.png"   
        )
        # return index, images[0] if images else None
        return index, normalize_image(images[0]) if images else None
    except Exception as e:
        # print(f"[generate error] index={index} error={e}")
        print(f"[generate error] index={index} error={e}")
        return index, None


def normalize_image(data):
    # unwrap nested structures safely
    while isinstance(data, list) and len(data) > 0:
        data = data[0]
    return data


@router.post("/generate", summary="Generate Instagram campaign images (returns ZIP)")
async def generate_campaign(
    request: Request,
    prompt: str = Form(...),
    brand_image: UploadFile = File(None),
    count: int = Form(30, ge=1, le=30),
):
    try:
        contents_base = [prompt]
        brand_name = os.path.splitext(brand_image.filename)[0] if brand_image else "campaign"  

        if brand_image:
            brand_bytes = await brand_image.read()
            contents_base.append(build_image_part(brand_bytes, brand_image.content_type))

        BATCH = 2 if count <= 5 else 5

        results: list[tuple[int, bytes | None]] = []
        for start in range(0, count, BATCH):
            batch_indices = range(start, min(start + BATCH, count))
            batch = await asyncio.gather(*[
                _generate_one(prompt, contents_base, i, brand_name)  
                for i in batch_indices
            ])
            results.extend(batch)
            if start + BATCH < count:
                await asyncio.sleep(1)

        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for idx, img_bytes in sorted(results):
                if not img_bytes:
                    continue

                img_bytes = normalize_image(img_bytes)

                # ensure bytes compatibility
                if isinstance(img_bytes, memoryview):
                    img_bytes = img_bytes.tobytes()

                if not isinstance(img_bytes, (bytes, bytearray)):
                    continue

                zf.writestr(
                    f"{brand_name}_gemini_{idx+1:02d}.png",
                    img_bytes
                )

        zip_buf.seek(0)
        # zip_buf = io.BytesIO()
        # with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        #     for idx, img_bytes in sorted(results):
        #         if img_bytes:
        #             zf.writestr(f"{brand_name}_gemini_{idx+1:02d}.png", img_bytes)
        # zip_buf.seek(0)

        return StreamingResponse(
            zip_buf,
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename={brand_name}_gemini.zip"}
        )

    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(500, str(e))