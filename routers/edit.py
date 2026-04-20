from fastapi import APIRouter, File, UploadFile, Form, HTTPException
from fastapi.responses import Response
from services.gemini import generate, build_image_part, make_output_filename
from instruction import INSTRUCTION
from fastapi import Request

router = APIRouter(prefix="/edit", tags=["edit"])


@router.post("/area", summary="Circle a region and edit (color/text/object)")
async def edit_area(
    request: Request,
    prompt: str = Form(...),
    base_image: UploadFile = File(...),
    mask_image: UploadFile = File(None),
):
    
    try:
        base_bytes = await base_image.read()

        contents = [prompt, build_image_part(base_bytes, base_image.content_type)]

        if mask_image:
            mask_bytes = await mask_image.read()
            contents.append(build_image_part(mask_bytes, mask_image.content_type))

            contents.insert(
                0,
                "The second image shows a circled/highlighted region. Edit only that area. " + prompt
            )
            contents.pop(1)

        images, filename = await generate(
            contents,
            INSTRUCTION,
            filename=make_output_filename(base_image.filename),
            aspect_ratio="1:1"
        )

        if not images:
            raise HTTPException(500, "No image returned from model")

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
        raise HTTPException(500, str(e))
















#--------------------- If need to stored locally -----------------------

# @router.post("/area", summary="Circle a region and edit (color/text/object)")
# async def edit_area(
#     prompt: str = Form(..., description="Describe the area and what to change"),
#     base_image: UploadFile = File(...),
#     mask_image: UploadFile = File(None, description="Optional: drawn circle/mask image"),
# ):
#     """
#     Send base image + optional mask (user-drawn circle overlay).
#     Prompt describes what area to target and what change to apply.
#     """
#     try:
#         base_bytes = await base_image.read()
#         contents = [prompt, build_image_part(base_bytes, base_image.content_type)]
        
#         if mask_image:
#             mask_bytes = await mask_image.read()
#             contents.append(build_image_part(mask_bytes, mask_image.content_type))
#             contents.insert(0, "The second image shows a circled/highlighted region. Edit only that area. " + prompt)
#             contents.pop(1)  # remove old prompt

#         images = await generate(contents, INSTRUCTION, filename=make_output_filename(base_image.filename), aspect_ratio="1:1")
#         if not images:
#             raise HTTPException(500, "No image returned from model")
        
#         output_name = make_output_filename(base_image.filename)
#         return Response(
#             content=images[0],
#             media_type="image/png",
#             headers={"Content-Disposition": f"attachment; filename={output_name}"}
#         )

#     except HTTPException:
#         raise
#     except Exception as e:
#         raise HTTPException(500, str(e))