from pydantic import BaseModel, EmailStr

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class PlateUpdate(BaseModel):
    detected_plate: str
