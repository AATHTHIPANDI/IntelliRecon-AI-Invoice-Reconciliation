from PIL import Image
import pytesseract

# Windows only
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def extract_text_from_image(image_path: str) -> str:
    """
    Extract text from an image using OCR.
    """

    try:
        image = Image.open(image_path)

        text = pytesseract.image_to_string(image)

        return text.strip()

    except Exception as e:
        raise Exception(f"OCR Error: {e}")