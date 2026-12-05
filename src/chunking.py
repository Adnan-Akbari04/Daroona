from langchain_text_splitters import RecursiveCharacterTextSplitter

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150

splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=[
        "\n\n",
        "\n",
        "؟ ",
        ". ",
        "! ",
        "؛ ",
        "، ",
        " ",
        ""
    ],
    keep_separator=True,
    strip_whitespace=True
)


def split_text(text: str) -> list[str]:
    if not text or not text.strip():
        return []

    return splitter.split_text(text)
