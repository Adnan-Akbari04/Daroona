from langchain_ollama import ChatOllama

MODEL_NAME = "mshojaei77/gemma3persian:latest"

llm = ChatOllama(
    model=MODEL_NAME,
    base_url="http://127.0.0.1:11434",
    temperature=0,
    num_ctx=8192,
    num_predict=512
)
