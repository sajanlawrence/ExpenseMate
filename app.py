import gradio as gr
import pandas as pd

from src import database
from src.llm import chat_with_llm

# Initialize SQLite tables on startup
database.init_db()


def load_dashboard_data():
    """Fetch latest expenses and category totals from SQLite for the UI."""
    # 1. Recent expenses for the table
    expense_data = database.query_expenses(limit=30)
    rows = expense_data["expenses"]
    total_spent = expense_data["total_amount"]

    if rows:
        df_expenses = pd.DataFrame(rows)[
            ["id", "expense_date", "category", "merchant", "amount", "note"]
        ]
        df_expenses.columns = ["ID", "Date", "Category", "Merchant", "Amount (₹)", "Note"]
    else:
        df_expenses = pd.DataFrame(
            columns=["ID", "Date", "Category", "Merchant", "Amount (₹)", "Note"]
        )

    # 2. Category totals for the bar chart
    cat_totals = database.get_category_totals()
    if cat_totals:
        df_categories = pd.DataFrame(cat_totals)
        df_categories.columns = ["Category", "Total"]
    else:
        df_categories = pd.DataFrame(columns=["Category", "Total"])

    summary_md = f"### Total Recorded Spend: ₹{total_spent:,.2f}"
    return summary_md, df_categories, df_expenses


def handle_message(user_message: str, history: list):
    """Process user chat input, run Gemini + tools, and refresh the chart/table."""
    history = history or []
    if not user_message or not user_message.strip():
        summary_md, df_categories, df_expenses = load_dashboard_data()
        return "", history, summary_md, df_categories, df_expenses

    # Run our existing LLM + tool-calling loop
    bot_reply = chat_with_llm(user_message=user_message, chat_history=history)

    # Append messages in Gradio 6's structured block format so src/llm.py reads them cleanly
    history = history + [
        {"role": "user", "content": [{"text": user_message, "type": "text"}]},
        {"role": "assistant", "content": [{"text": bot_reply, "type": "text"}]},
    ]

    # Reload updated SQLite data for the right-hand dashboard
    summary_md, df_categories, df_expenses = load_dashboard_data()
    return "", history, summary_md, df_categories, df_expenses


with gr.Blocks(title="ExpenseMate") as demo:
    gr.Markdown("# ExpenseMate\nLog expenses naturally or ask questions about your spending.")

    with gr.Row():
        # Left Column: Chat
        with gr.Column(scale=5):
            chatbot = gr.Chatbot(
                label="Chat",
                height=520,
            )
            with gr.Row():
                msg_input = gr.Textbox(
                    placeholder="Type an expense or ask a question...",
                    show_label=False,
                    scale=4,
                    autofocus=True,
                )
                send_btn = gr.Button("Send", variant="primary", scale=1)

            gr.Examples(
                examples=[
                    ["Spent 450 on lunch at Truffles and 220 for an Uber today"],
                    ["Set my monthly Food budget to 8000"],
                    ["How much did I spend on Food this month?"],
                    ["Delete my last expense"],
                ],
                inputs=msg_input,
            )

        # Right Column: Live SQLite Chart & Table
        with gr.Column(scale=5):
            total_display = gr.Markdown("### Total Recorded Spend: ₹0.00")

            category_chart = gr.BarPlot(
                x="Category",
                y="Total",
                title="Spending by Category (₹)",
                x_title="Category",
                y_title="Amount (₹)",
                height=260,
            )

            expense_table = gr.Dataframe(
                label="Recent Transactions",
                interactive=False,
                wrap=True,
            )

    # Populate chart and table on initial page load
    demo.load(
        fn=load_dashboard_data,
        inputs=None,
        outputs=[total_display, category_chart, expense_table],
    )

    # Refresh chat + chart + table on Enter or Send button click
    for trigger in (msg_input.submit, send_btn.click):
        trigger(
            fn=handle_message,
            inputs=[msg_input, chatbot],
            outputs=[msg_input, chatbot, total_display, category_chart, expense_table],
        )


if __name__ == "__main__":
    demo.launch()
