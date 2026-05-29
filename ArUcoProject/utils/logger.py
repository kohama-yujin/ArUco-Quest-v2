class Log:
    GREEN = "\033[92m"
    BLUE = "\033[94m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    RESET = "\033[0m"

def log(msg, color):
    print(f"{color}{msg}{Log.RESET}")
