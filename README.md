

# ExpenseMate

A lightweight, local-first personal expense tracker powered by **Google Gemini (`gemini-3.5-flash-lite`)**, **SQLite**, and **Gradio**. Log expenses in natural language, query spending totals, set category budgets, and monitor live category charts through a conversational interface.

## Features

- **Natural Language Expense Logging:** Log single or multiple expenses in one sentence (e.g., *"Spent 450 on lunch at Truffles and 220 for an Uber today"*).
- **Explicit Tool-Calling Loop:** Uses the `google-genai` SDK with deterministic Python tools (`log_expense`, `get_expenses`, `delete_expense`, `set_category_budget`) so all math and database writes happen reliably in code.
- **Category Budgets:** Set monthly spending caps per category and receive automatic budget status updates when logging expenses.
- **Local SQLite Storage:** All expenses and budgets are stored locally in `data/expenses.db`.
- **Interactive Gradio Dashboard:** Conversational chat interface paired with a live category spending bar chart and recent transactions table.

## Project Structure

    ExpenseMate/
    ├── app.py              # Gradio UI (Chat + live SQLite charts & table)
    ├── pyproject.toml      # Project configuration and dependencies (managed by uv)
    ├── requirements.txt    # Pinned dependency list
    ├── .gitignore          # Excludes .env, .venv, and local SQLite data
    └── src/
        ├── __init__.py
        ├── database.py     # SQLite schema initialization, queries, and aggregations
        ├── tools.py        # Typed Python functions exposed to Gemini as tools
        ├── prompts.py      # Dynamic system prompt with current date context
        └── llm.py          # Gemini client and manual function-calling execution loop

## Setup & Installation

### 1. Clone the repository

    git clone https://github.com/<your-username>/ExpenseMate.git
    cd ExpenseMate

### 2. Install dependencies with `uv`

    uv sync

*(Or using standard pip: `pip install -r requirements.txt`)*

### 3. Configure your Gemini API key

Create a `.env` file in the project root:

    GEMINI_API_KEY=your_gemini_api_key_here

### 4. Run the application

    uv run app.py

Open the local URL displayed in your terminal (typically `http://127.0.0.1:7860`).

## Example Prompts

- *"Spent 350 on lunch at Swiggy today"*
- *"Log 1200 for groceries and 180 for auto yesterday"*
- *"Set my monthly Food budget to 8000"*
- *"How much did I spend on Food this month?"*
- *"Delete my last expense"*

<img width="1401" height="701" alt="Screenshot 2026-12-04 at 5 03 33 PM" src="https://github.com/user-attachments/assets/6083e433-f854-4c1b-849e-fbf546717e0d" />
<img width="1468" height="745" alt="Screenshot 2026-12-04 at 5 03 15 PM" src="https://github.com/user-attachments/assets/a8f83715-9fc0-4127-aaec-31f3badeeb61" />

