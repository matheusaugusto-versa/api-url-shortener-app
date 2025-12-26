from pydantic import BaseModel
from typing import Optional


class URLInput(BaseModel):
    """ Modelo para entrada de URL longa """
    long_url: str
    expiration_days: int = 30

class URLResponse(BaseModel):
    """ Modelo para resposta de URL encurtada """
    id: str
    long_url: str
    access_count: int