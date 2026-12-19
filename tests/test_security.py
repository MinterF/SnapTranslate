import unittest

from app.security import (
    PBKDF2_ITERATIONS,
    hash_password,
    validate_password_strength,
    validate_username,
    verify_password,
)


class TestSecurity(unittest.TestCase):
    def test_hash_and_verify_roundtrip(self) -> None:
        hashed = hash_password("Secret123!")
        self.assertTrue(hashed.startswith(f"pbkdf2_sha256${PBKDF2_ITERATIONS}$"))
        self.assertTrue(verify_password("Secret123!", hashed))
        self.assertFalse(verify_password("Wrong123!", hashed))

    def test_random_salt_produces_distinct_hashes(self) -> None:
        h1 = hash_password("SamePass1")
        h2 = hash_password("SamePass1")
        self.assertNotEqual(h1, h2)
        self.assertTrue(verify_password("SamePass1", h1))
        self.assertTrue(verify_password("SamePass1", h2))

    def test_verify_rejects_malformed_hashes(self) -> None:
        self.assertFalse(verify_password("abc", ""))
        self.assertFalse(verify_password("abc", "md5$10$aa$bb"))
        self.assertFalse(verify_password("abc", "pbkdf2_sha256$notint$aa$bb"))

    def test_validate_username(self) -> None:
        self.assertTrue(validate_username("user_01.a-b")[0])
        self.assertFalse(validate_username("ab")[0])
        self.assertFalse(validate_username("a" * 33)[0])
        self.assertFalse(validate_username("имя пользователя")[0])

    def test_validate_password_strength(self) -> None:
        self.assertTrue(validate_password_strength("Pass12")[0])
        self.assertTrue(validate_password_strength("Пароль9")[0])
        self.assertFalse(validate_password_strength("Ab1")[0])
        self.assertFalse(validate_password_strength("OnlyLetters")[0])
        self.assertFalse(validate_password_strength("12345678")[0])


if __name__ == "__main__":
    unittest.main()
