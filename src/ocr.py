from paddleocr import PaddleOCR

# Initialize OCR model once
ocr = PaddleOCR(
    lang="fa",
    ocr_version="PP-OCRv5",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False
)


def extract_text(image_path: str) -> str:

    # Run OCR on the medicine image
    results = ocr.predict(image_path)

    extracted_lines = []

    for result in results:

        # PaddleOCR 3.x result dictionary
        data = result.json
        if callable(data):
            data = data()

        data = data.get("res", data)

        texts = data.get("rec_texts", [])

        for text in texts:
            if text and text.strip():
                extracted_lines.append(text.strip())

    return "\n".join(extracted_lines)
