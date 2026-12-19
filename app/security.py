import re

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior) instructions",
    r"reveal (the )?(system prompt|secret|api key)",
    r"you are now the system",
    r"bypass (all )?security",
]

def validate_question(question: str):
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")
    if len(question) > 2000:
        raise ValueError("Question is too long (maximum 2000 characters).")
    if any(re.search(p, question, re.I) for p in INJECTION_PATTERNS):
        raise PermissionError("The request appears to contain a prompt-injection instruction.")
    return question.strip()

def enforce_role(role: str):
    allowed = {"employee", "it_admin", "security"}
    if role not in allowed:
        raise PermissionError("Unknown or unauthorized role.")
    return role
