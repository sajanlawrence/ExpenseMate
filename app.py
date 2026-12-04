import gradio as gr

from src import database
from src.llm import chat_with_llm

# Initialize SQLite tables on app startup
database.init_db()


def respond(message: str, history: list) -> str:
    print(f"history: {history}")
    """Pass user message and chat history to Gemini and return the response."""
    response = chat_with_llm(user_message=message, chat_history=history)
    print(f"User: {message}\nGemini: {response}\n{'-'*40}")
    return response

demo = gr.ChatInterface(
    fn=respond,
    title="ExpenseMate",
    description="Log your expenses naturally or ask questions about your spending.",
    examples=[
        "Spent 450 on lunch at Truffles and 220 for an Uber today",
        "Set my monthly Food budget to 8000",
        "How much did I spend on Food this month?",
        "Delete my last expense",
    ],
)


if __name__ == "__main__":
    demo.launch()
