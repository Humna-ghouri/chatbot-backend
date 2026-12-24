# from bson import ObjectId
# from datetime import datetime

# from backend.database import db

# from backend.models.chat_model import chat_document
# from backend.models.message_model import message_document


# # ---------------- CREATE CHAT ----------------

# async def create_chat(user_id: str):

#     chat = chat_document(user_id)

#     result = await db.chats.insert_one(chat)

#     chat["_id"] = str(result.inserted_id)

#     return chat


# # ---------------- GET CHAT ----------------

# async def get_chat(chat_id: str):

#     chat = await db.chats.find_one(
#         {
#             "_id": ObjectId(chat_id),
#             "deleted": False
#         }
#     )

#     if not chat:
#         return None

#     chat["_id"] = str(chat["_id"])

#     return chat


# # ---------------- SAVE MESSAGE ----------------

# async def save_message(chat_id, role, content):

#     message = message_document(
#         chat_id,
#         role,
#         content
#     )

#     await db.messages.insert_one(message)

#     await db.chats.update_one(
#         {
#             "_id": ObjectId(chat_id)
#         },
#         {
#             "$set": {
#                 "updated_at": datetime.utcnow(),
#                 "last_message": content
#             },
#             "$inc": {
#                 "message_count": 1
#             }
#         }
#     )

#     return message


# # ---------------- GET CHAT HISTORY ----------------

# async def get_messages(chat_id):

#     cursor = db.messages.find(
#         {
#             "chat_id": chat_id
#         }
#     ).sort("created_at", 1)

#     messages = []

#     async for msg in cursor:

#         msg["_id"] = str(msg["_id"])

#         messages.append(msg)

#     return messages


# # ---------------- EDIT MESSAGE ----------------

# async def edit_message(message_id, text):

#     await db.messages.update_one(
#         {
#             "_id": ObjectId(message_id)
#         },
#         {
#             "$set": {
#                 "content": text,
#                 "edited": True,
#                 "updated_at": datetime.utcnow()
#             }
#         }
#     )


# # ---------------- DELETE CHAT ----------------

# async def delete_chat(chat_id):

#     await db.chats.update_one(
#         {
#             "_id": ObjectId(chat_id)
#         },
#         {
#             "$set": {
#                 "deleted": True
#             }
#         }
#     )