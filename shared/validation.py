USERNAME_MIN_LENGTH = 4
USERNAME_MAX_LENGTH = 32


def check_username(username: str) -> str:
    if len(username) == 0:
        return "can not be empty"
    if len(username) < USERNAME_MIN_LENGTH:
        return "too short"
    if len(username) > USERNAME_MAX_LENGTH:
        return "too long"
    
    allowed_chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"
    for char in username:
        if char not in allowed_chars:
            return "only alphanumeric characters and \"_\" allowed"
    
    return "ok"
