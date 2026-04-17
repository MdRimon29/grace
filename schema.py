from pydantic import BaseModel

class prompt_base(BaseModel):
    input_msg : str