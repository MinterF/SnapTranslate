from PIL import Image, ImageEnhance, ImageFilter, ImageOps


def preprocess_image(
    image: Image.Image,
    upscale: bool = True,
    contrast: float = 1.25,
    auto_invert: bool = True,
) -> Image.Image:
    """
    Конвейер предобработки изображения перед подачей в LSTM-модель Tesseract 5:
    1. Перевод в RGB;
    2. Увеличение мелких фрагментов экрана методом LANCZOS;
    3. Повышение контраста и резкости;
    4. Перевод в оттенки серого и адаптивная инверсия тёмного фона.
    """
    img = image.convert("RGB")
    width, height = img.size

    if upscale and (width < 650 or height < 140):
        scale = 2
        img = img.resize((width * scale, height * scale), Image.Resampling.LANCZOS)

    if contrast != 1.0:
        img = ImageEnhance.Contrast(img).enhance(max(0.5, min(2.5, contrast)))

    img = ImageEnhance.Sharpness(img).enhance(1.25)
    gray = img.convert("L")

    if auto_invert:
        hist = gray.histogram()
        total_pixels = sum(hist) or 1
        mean_brightness = sum(i * count for i, count in enumerate(hist)) / total_pixels
        if mean_brightness < 115:
            gray = ImageOps.invert(gray)

    # Лёгкое подавление пиксельного шума при очень мелком шрифте
    if width < 300:
        gray = gray.filter(ImageFilter.MedianFilter(size=3))

    return gray
