
import json
import re
import unicodedata
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_DIR = BASE_DIR / "data" / "raw" / "boroshor"
OUTPUT_DIR = BASE_DIR / "data" / "processed" / "boroshor"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def clean_text(text):
    if not isinstance(text, str):
        return ""

    # 1. Normalize Unicode
    text = unicodedata.normalize("NFC", text)

    # 2. Normalize Persian characters
    text = text.replace("ي", "ی")
    text = text.replace("ك", "ک")

    # 3. Convert literal escaped newlines, if present
    text = text.replace("\\r\\n", "\n")
    text = text.replace("\\n", "\n")

    # 4. Normalize actual Windows/Unix line endings
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # 5. Remove invisible direction-control characters
    text = re.sub(
        r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]",
        "",
        text
    )

    # 6. Normalize spaces within each line
    lines = []

    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()
        lines.append(line)

    text = "\n".join(lines)

    # 7. Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 8. Remove duplicate spaces
    text = text.strip()

    return text


def clean_medicines():
    files = sorted(INPUT_DIR.glob("*.json"))

    print("Found medicines:", len(files))

    cleaned_count = 0
    failed = []

    for file_path in files:
        try:
            with open(
                file_path,
                "r",
                encoding="utf-8"
            ) as file:
                medicine = json.load(file)

            if not isinstance(medicine, dict):
                raise ValueError("Invalid medicine record")

            content = clean_text(
                medicine.get("content", "")
            )

            name = clean_text(
                medicine.get("name_fa", "")
            )

            if not name or len(content) < 300:
                raise ValueError(
                    "Missing name or insufficient content"
                )

            cleaned_medicine = {
                "name_fa": name,
                "source_url": medicine.get("source_url", ""),
                "crawled_at": medicine.get("crawled_at"),
                "content": content
            }

            output = OUTPUT_DIR / file_path.name

            with open(
                output,
                "w",
                encoding="utf-8"
            ) as file:
                json.dump(
                    cleaned_medicine,
                    file,
                    ensure_ascii=False,
                    indent=2
                )

            cleaned_count += 1

        except (OSError, ValueError, TypeError) as error:
            failed.append({
                "file": file_path.name,
                "error": str(error)
            })

    print("\nCleaning completed!")
    print("Successfully cleaned:", cleaned_count)
    print("Failed:", len(failed))
    print("Output:", OUTPUT_DIR)

    if failed:
        error_file = (
            BASE_DIR / "data" / "processed"
            / "cleaning_errors.json"
        )

        with open(
            error_file,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                failed,
                file,
                ensure_ascii=False,
                indent=2
            )


if __name__ == "__main__":
    clean_medicines()
