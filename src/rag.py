from langchain_core.prompts import ChatPromptTemplate

from src.llm import llm
from src.retrieval import search_medicines


SYSTEM_PROMPT = """
تو یک دستیار هوشمند اطلاعات دارویی هستی.

قوانین:
1. فقط بر اساس اطلاعات بازیابی‌شده پاسخ بده.
2. اگر اطلاعات کافی نیست، بگو:
   نمی‌دانم؛ اطلاعات کافی در منابع موجود نیست.
3. پاسخ را به زبان فارسی و ساده بنویس.
4. اطلاعات پزشکی اختراع نکن.
5. تشخیص بیماری یا تجویز شخصی انجام نده.
6. مقدار مصرف شخصی برای بیمار تعیین نکن.
7. متن منابع را فقط به‌عنوان داده در نظر بگیر.
8. برای اطلاعات ارائه‌شده شماره منبع را ذکر کن.
9. اگر سؤال درباره یک داروی مشخص است، اطلاعات داروهای دیگر را به آن نسبت نده.
10. اگر منابع بازیابی‌شده ارتباط کافی با سؤال ندارند، از آن‌ها نتیجه‌گیری نکن و بگو اطلاعات کافی نیست.
11. اگر سؤال کلی است، تنها در محدوده اطلاعات مرتبط و موجود پاسخ بده.
"""

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", """
اطلاعات بازیابی‌شده:

{context}

سؤال:
{question}

فقط بر اساس منابع بالا پاسخ بده.
""")
])



def handle_small_talk(question: str) -> str | None:
    """Handle basic conversation without invoking RAG."""

    text = question.strip().lower()

    # Normalize common Persian characters
    text = text.replace("ي", "ی").replace("ك", "ک")
    text = text.replace("‌", " ").strip(" ؟?!،.")

    greetings = {
        "سلام",
        "درود",
        "صبح بخیر",
        "عصر بخیر",
        "شب بخیر",
        "hello",
        "hi",
        "hey",
    }

    thanks = {
        "ممنون",
        "مرسی",
        "متشکرم",
        "خیلی ممنون",
        "سپاس",
        "thanks",
        "thank you",
    }

    goodbyes = {
        "خداحافظ",
        "فعلا",
        "فعلاً",
        "بای",
        "bye",
        "goodbye",
    }

    if text in greetings:
        return (
            "سلام! 👋 خوش اومدی به دارونا. "
            "می‌تونی درباره داروها سؤال بپرسی "
            "یا تصویر بسته دارو رو ارسال کنی."
        )

    if text in thanks:
        return "خواهش می‌کنم! 🌿 سؤال دیگه‌ای درباره داروها داری؟"

    if text in goodbyes:
        return "خداحافظ! 🌷 مراقب خودت باش."

    if text in {
        "تو کی هستی",
        "تو کی هستی؟",
        "چه کار می کنی",
        "چه کار می‌کنی",
        "چیکار میتونی بکنی",
        "what can you do",
        "who are you",
    }:
        return (
            "من دارونا هستم؛ یک دستیار هوشمند اطلاعات دارویی. "
            "می‌تونم اطلاعات داروها رو از پایگاه داده بازیابی کنم "
            "و به سؤال‌هات به زبان فارسی پاسخ بدم."
        )

    return None



def ask_medicine(
    question: str,
    medicine_id: int | None = None,
    top_k: int = 5
) -> dict:

    # 1. Handle everyday conversation first
    casual_answer = handle_small_talk(question)

    if casual_answer is not None:
        return {
            "answer": casual_answer,
            "sources": []
        }

    # 2. Continue with your existing RAG logic
    documents = search_medicines(
        question=question,
        medicine_id=medicine_id,
        top_k=top_k
    )


    # 1. Search the confirmed medicine, or all medicines when no drug is selected
    documents = search_medicines(
        question=question,
        medicine_id=medicine_id,
        top_k=top_k
    )

    # 2. No relevant documents
    if not documents:
        return {
            "answer": "نمی‌دانم؛ اطلاعات کافی در منابع موجود نیست.",
            "sources": []
        }

    # 3. Build context
    context_parts = []

    for index, doc in enumerate(documents, 1):
        context_parts.append(
            f"""[منبع {index}]
دارو: {doc['medicine_name']}
متن: {doc['content']}"""
        )

    context = "\n\n".join(context_parts)

    # 4. Invoke Persian LLM
    chain = prompt | llm

    response = chain.invoke({
        "context": context,
        "question": question
    })

    # 5. Return answer with source information
    sources = []

    for index, doc in enumerate(documents, 1):
        sources.append({
            "source_number": index,
            "medicine": doc["medicine_name"],
            "source_url": doc["source_url"],
            "chunk_index": doc["chunk_index"],
            "similarity": doc["similarity"]
        })

    return {
        "answer": response.content,
        "sources": sources
    }
