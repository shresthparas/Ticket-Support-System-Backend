
# # backend/app/models.py

# from pydantic import BaseModel, Field, BeforeValidator, ConfigDict,EmailStr
# from typing import Optional, Annotated
# from datetime import datetime
# from bson import ObjectId

# # Custom type for ObjectId to Pydantic string conversion
# PyObjectId = Annotated[str, BeforeValidator(str)]

# class TicketSchema(BaseModel):
#     title: str = Field(..., min_length=3, max_length=50, description="The title of the ticket")
#     description: str = Field(..., min_length=3, max_length=500, description="The detailed description of the issue or feedback")
#     category: str = Field(..., description="The category of the ticket, e.g., 'Bug', 'Feedback'")
    
#     status: str = Field(default="Open", description="The current status of the ticket")
#     created: datetime = Field(default_factory=datetime.utcnow, description="The UTC timestamp when the ticket was created")
#     image_url: Optional[str] = Field(default=None, description="The URL of the uploaded image, if any")


#     #apidocs
#     model_config = ConfigDict(
#         json_schema_extra = {
#             "example": {
#                 "title": "Login Button Not Working",
#                 "description": "Users are reporting that clicking the login button does nothing. No errors in the console.",
#                 "category": "Bug",
#             }
#         }
#     )


# class TicketInDB(TicketSchema):

#     id: PyObjectId = Field(default_factory=ObjectId) 

#     model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True) #both parm use to handle objid


# class UpdateTicketSchema(BaseModel):
#     title: Optional[str] = Field(None, min_length=3, max_length=50, description="The new title of the ticket")
#     description: Optional[str] = Field(None, min_length=3, max_length=500, description="The new description")
#     category: Optional[str] = Field(None, description="The new category")
#     status: Optional[str] = Field(None, description="The new status, e.g., 'In Progress' or 'Closed'")
#     image_url: Optional[str] = Field(None, description="The new image URL (cannot be uploaded via PUT currently)")

#     model_config = ConfigDict(
#         json_schema_extra = {
#             "example": {
#                 "title": "Updated: Login Button Not Working",
#                 "status": "In Progress"
#             }
#         }
#     )


# class UserInDB(BaseModel):
#     id: PyObjectId = Field(alias="_id", default_factory=ObjectId) # MongoDB's _id is mapped to 'id' here
#     username: str = Field(..., min_length=3, max_length=50)
#     email: EmailStr # Validates format as email
#     hashed_password: str # Stores the hashed password

#     model_config = ConfigDict(
#         json_schema_extra={"example": {"username": "testuser", "email": "test@example.com", "hashed_password": "somehashedpassword"}},
#         populate_by_name=True, # IMPORTANT: Allows access by field name OR alias (e.g., obj.id or obj._id)
#         arbitrary_types_allowed=True # Allows Pydantic to handle ObjectId
#     )

# # Schema for user registration request body
# class UserRegister(BaseModel):
#     username: str = Field(..., min_length=3, max_length=50)
#     email: EmailStr
#     password: str = Field(..., min_length=6) 

#     model_config = ConfigDict(
#         json_schema_extra={"example": {"username": "newuser", "email": "new@example.com", "password": "securepassword123"}}
#     )

# # Schema for user data in API response (Backend -> Frontend, without password)
# # CRITICAL FIX: UserOut now inherits from UserInDB and handles the alias mapping,
# # but it EXCLUDES the sensitive hashed_password field.
# class UserOut(UserInDB): # <--- CHANGE: Inherit from UserInDB
#     # No need to redefine 'id', 'username', 'email' - they are inherited.
#     # We just need to exclude 'hashed_password' from the output.
#     hashed_password: str = Field(exclude=True) # Exclude hashed_password from response

#     model_config = ConfigDict(
#         from_attributes=True, # Still good practice for converting from DB objects
#         json_schema_extra={"example": {"id": "1a2b3c4d5e6f7a8b9c0d1e2f", "username": "newuser", "email": "new@example.com"}}
#     )

# backend/app/models.py

from pydantic import BaseModel, Field, BeforeValidator, ConfigDict, EmailStr
from typing import Optional, Annotated
from datetime import datetime
from bson import ObjectId

# Custom type for ObjectId to Pydantic string conversion
PyObjectId = Annotated[str, BeforeValidator(str)]  #annotated validate type

class TicketSchema(BaseModel):
    title: str = Field(..., min_length=3, max_length=50)
    description: str = Field(..., min_length=3, max_length=500)
    category: str = Field(...)
    
    status: str = Field(default="Open")
    created: datetime = Field(default_factory=datetime.utcnow)
    image_url: Optional[str] = Field(default=None)

    model_config = ConfigDict(
        json_schema_extra = {
            "example": {"title": "Bug Report", "description": "App crashes.", "category": "Bug"}
        }
    )

class TicketInDB(TicketSchema):
    id: PyObjectId = Field(default_factory=ObjectId) 

    model_config = ConfigDict(
        populate_by_name=True,        #allow access by field aliases
        arbitrary_types_allowed=True, #require to handle objectid
        json_schema_extra={"example": {"id": "123", "title": "Ticket Example", "category": "Feedback", "status": "Open", "created": "2025-01-01T00:00:00Z"}}
    )

class UpdateTicketSchema(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=50)
    description: Optional[str] = Field(None, min_length=3, max_length=500)
    category: Optional[str] = Field(None)
    status: Optional[str] = Field(None)
    image_url: Optional[str] = Field(None)

    model_config = ConfigDict(json_schema_extra={"example": {"status": "In Progress"}})

# # User Models for Authentication 


#for datq fetch from mongodb
class UserInDB(BaseModel):
    id: PyObjectId = Field(alias="_id", default_factory=ObjectId)
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    hashed_password: str

    model_config = ConfigDict(
        json_schema_extra={"example": {"username": "testuser", "email": "test@example.com", "hashed_password": "somehashedpassword"}},
        populate_by_name=True,
        arbitrary_types_allowed=True
    )

#body for api/resister endpoint
class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)

    model_config = ConfigDict(
        json_schema_extra={"example": {"username": "newuser", "email": "new@example.com", "password": "securepassword123"}}
    )

    #responce model for api endpoint 
class UserOut(BaseModel): 
    
    id: PyObjectId = Field(alias="_id", description="User ID") 
    username: str
    email: EmailStr

    model_config = ConfigDict(
        populate_by_name=True, # converting '_id' in input_value to 'id'
        from_attributes=True, # Allows it to be built from objects, even if keys don't match
        arbitrary_types_allowed=True, 
        json_schema_extra={"example": {"id": "1a2b3c4d5e6f7a8b9c0d1e2f", "username": "newuser", "email": "new@example.com"}}
    )