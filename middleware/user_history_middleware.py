# from fastapi import Request
# from sqlalchemy.ext.asyncio import AsyncSession
# # from models.year_2024.jo_user_history import UserHistoryModel
# from models.year_2024.jo_log import JOMetaLogModel
# from db import AsyncSessionLocal  # Import your async database session creator

# async def user_history_middleware(request: Request, call_next):
#     # Create a new async database session
#     async with AsyncSessionLocal() as session:
#         request.state.db = session
        
#         try:
#             # Execute the request
#             response = await call_next(request)

#             # Get the database session
#             db: AsyncSession = request.state.db

#             # Get the current user ID (assuming you've implemented authentication)
#             user_id = request.state.user.id if hasattr(request.state, 'user') else None

#             # Create log entry
#             log_entry = JOMetaLogModel(
#                 endpoint=str(request.url),
#                 method=request.method,
#                 status_code=response.status_code,
#                 user_id=user_id,
#                 # ... other log fields ...
#             )
#             db.add(log_entry)
#             await db.flush()  # Get log_entry's ID

#             # Create user history record
#             if user_id:
#                 history_entry = UserHistoryModel(
#                     user_id=user_id,
#                     action=f"{request.method} {request.url.path}",
#                     details=f"Status: {response.status_code}",
#                     log_id=log_entry.id
#                 )
#                 db.add(history_entry)

#             # Commit the transaction
#             await db.commit()

#             return response
#         except Exception as e:
#             await db.rollback()
#             raise e
#         finally:
#             # The session will be automatically closed at the end of the async with block
#             request.state.db = None