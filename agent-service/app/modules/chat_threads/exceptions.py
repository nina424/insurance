from app.core.exceptions import ApplicationError

class ChatThreadNotFound(ApplicationError):

    status_code:int=400
    code:str="chat_thread_not_found"
    message:str="会话不存在或不属于当前用户"



