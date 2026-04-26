from app.validators import normalize_inquiry, normalize_name, normalize_phone


def test_normalize_phone_ru_formats() -> None:
    assert normalize_phone("+7 999 123-45-67") == "+79991234567"
    assert normalize_phone("8 (999) 123 45 67") == "+79991234567"
    assert normalize_phone("9991234567") == "+79991234567"


def test_normalize_phone_rejects_garbage() -> None:
    assert normalize_phone("") is None
    assert normalize_phone("hello") is None
    assert normalize_phone("123") is None


def test_normalize_name() -> None:
    assert normalize_name("Иван") == "Иван"
    assert normalize_name("  Ivan  Petrov ") == "Ivan Petrov"
    assert normalize_name("") is None
    assert normalize_name("12345") is None
    assert normalize_name("a") is None


def test_normalize_inquiry() -> None:
    assert normalize_inquiry("нужен бот") == "нужен бот"
    assert normalize_inquiry("  ab  ") is None
    assert normalize_inquiry("x" * 5000) is None
