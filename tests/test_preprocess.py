import unittest

from PIL import Image

from app.ocr.preprocess import preprocess_image


class TestPreprocessImage(unittest.TestCase):
    def test_small_image_is_upscaled_and_converted_to_grayscale(self) -> None:
        img = Image.new("RGB", (200, 80), color=(240, 240, 240))
        out = preprocess_image(img, upscale=True, contrast=1.25, auto_invert=True)
        self.assertEqual(out.mode, "L")
        self.assertEqual(out.size, (400, 160))

    def test_large_image_is_not_upscaled(self) -> None:
        img = Image.new("RGB", (800, 240), color=(240, 240, 240))
        out = preprocess_image(img, upscale=True, contrast=1.0, auto_invert=True)
        self.assertEqual(out.size, (800, 240))

    def test_dark_background_is_auto_inverted(self) -> None:
        img = Image.new("RGB", (700, 200), color=(20, 20, 20))
        out = preprocess_image(img, upscale=False, contrast=1.0, auto_invert=True)
        self.assertGreater(out.getpixel((10, 10)), 200)

    def test_light_background_is_preserved(self) -> None:
        img = Image.new("RGB", (700, 200), color=(235, 235, 235))
        out = preprocess_image(img, upscale=False, contrast=1.0, auto_invert=True)
        self.assertGreater(out.getpixel((10, 10)), 200)


if __name__ == "__main__":
    unittest.main()
