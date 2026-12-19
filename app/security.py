import hashlib
import hmac
import os
import re
from typing import Tuple

PBKDF2_ITERATIONS = 120_000


def hash_password(password: str, salt_hex: str = "") -> str:
    """Хеширует пароль алгоритмом PBKDF2-HMAC-SHA256 с криптостойкой солью."""
    if not salt_hex:
        salt_hex = os.urandom(16).hex()
    salt_bytes = bytes.fromhex(salt_hex)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_hex}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Проверяет соответствие пароля сохранённому PBKDF2-хешу за постоянное время."""
    try:
        algo, iter_str, salt_hex, expected_hex = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt_bytes = bytes.fromhex(salt_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, iterations).hex()
        return hmac.compare_digest(actual, expected_hex)
    except Exception:
        return False


def validate_username(username: str) -> Tuple[bool, str]:
    """Проверяет корректность логина пользователя."""
    clean = username.strip()
    if len(clean) < 3 or len(clean) > 32:
        return False, "Логин должен содержать от 3 до 32 символов."
    if not re.match(r"^[a-zA-Z0-9_.-]+$", clean):
        return False, "Логин может содержать только латинские буквы, цифры и символы _ . -"
    return True, ""


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """Проверяет минимальные требования к надёжности пароля."""
    if len(password) < 6:
        return False, "Пароль должен содержать не менее 6 символов."
    if not re.search(r"[A-Za-zА-Яа-я]", password) or not re.search(r"\d", password):
        return False, "Пароль должен содержать как минимум одну букву и одну цифру."
    return True, ""
