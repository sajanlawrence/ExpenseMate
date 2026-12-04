import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure data directory exists relative to project root
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "expenses.db"


def get_connection() -> sqlite3.Connection:
    """Create and return a SQLite connection with row factory enabled."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Allows accessing columns by name
    return conn


def init_db() -> None:
    """Create the expenses and budgets tables if they do not exist."""
    with get_connection() as conn:
        cursor = conn.cursor()

        # Main expenses table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                currency TEXT DEFAULT 'INR',
                category TEXT NOT NULL,
                merchant TEXT,
                note TEXT,
                expense_date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Optional monthly category budgets table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                category TEXT PRIMARY KEY,
                monthly_limit REAL NOT NULL
            )
        """)
        conn.commit()


def insert_expense(
    amount: float,
    category: str,
    expense_date: str,
    merchant: str = "",
    note: str = "",
    currency: str = "INR",
) -> Dict[str, Any]:
    """Insert a new expense record and return the inserted row + monthly category total."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO expenses (amount, currency, category, merchant, note, expense_date)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (amount, currency, category, merchant, note, expense_date),
        )
        expense_id = cursor.lastrowid

        # Calculate current month's spending for this category (for budget checks)
        month_prefix = expense_date[:7]  # 'YYYY-MM'
        cursor.execute(
            """
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM expenses
            WHERE category = ? AND expense_date LIKE ?
            """,
            (category, f"{month_prefix}%"),
        )
        monthly_spent = cursor.fetchone()["total"]

        # Check if a budget exists for this category
        cursor.execute(
            "SELECT monthly_limit FROM budgets WHERE category = ?",
            (category,),
        )
        budget_row = cursor.fetchone()
        monthly_limit = budget_row["monthly_limit"] if budget_row else None

        conn.commit()

    return {
        "id": expense_id,
        "amount": amount,
        "currency": currency,
        "category": category,
        "merchant": merchant,
        "note": note,
        "expense_date": expense_date,
        "monthly_category_spent": monthly_spent,
        "monthly_category_limit": monthly_limit,
    }


def query_expenses(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 50,
) -> Dict[str, Any]:
    """Filter expenses and return matching rows along with the exact SQL sum."""
    conditions = []
    params: List[Any] = []

    if start_date:
        conditions.append("expense_date >= ?")
        params.append(start_date)
    if end_date:
        conditions.append("expense_date <= ?")
        params.append(end_date)
    if category:
        conditions.append("category = ?")
        params.append(category)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    with get_connection() as conn:
        cursor = conn.cursor()

        # Fetch matching rows
        cursor.execute(
            f"""
            SELECT id, expense_date, category, merchant, amount, currency, note
            FROM expenses
            {where_clause}
            ORDER BY expense_date DESC, id DESC
            LIMIT ?
            """,
            (*params, limit),
        )
        rows = [dict(row) for row in cursor.fetchall()]

        # Compute exact total in SQLite (across all matching rows, not just LIMIT)
        cursor.execute(
            f"""
            SELECT COALESCE(SUM(amount), 0) AS total_amount, COUNT(*) AS count
            FROM expenses
            {where_clause}
            """,
            params,
        )
        summary = dict(cursor.fetchone())

    return {
        "total_amount": round(summary["total_amount"], 2),
        "count": summary["count"],
        "expenses": rows,
    }


def delete_expense(expense_id: Optional[int] = None) -> Dict[str, Any]:
    """Delete a specific expense by ID, or delete the most recent entry if ID is None."""
    with get_connection() as conn:
        cursor = conn.cursor()

        if expense_id is None:
            cursor.execute(
                "SELECT * FROM expenses ORDER BY id DESC LIMIT 1"
            )
        else:
            cursor.execute(
                "SELECT * FROM expenses WHERE id = ?",
                (expense_id,),
            )

        target = cursor.fetchone()
        if not target:
            return {"deleted": False, "reason": "No matching expense found."}

        target_dict = dict(target)
        cursor.execute("DELETE FROM expenses WHERE id = ?", (target_dict["id"],))
        conn.commit()

    return {"deleted": True, "removed_expense": target_dict}


def set_budget(category: str, monthly_limit: float) -> Dict[str, Any]:
    """Set or update a monthly spending limit for a category."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO budgets (category, monthly_limit)
            VALUES (?, ?)
            ON CONFLICT(category) DO UPDATE SET monthly_limit = excluded.monthly_limit
            """,
            (category, monthly_limit),
        )
        conn.commit()

    return {"category": category, "monthly_limit": monthly_limit}


def get_category_totals() -> List[Dict[str, Any]]:
    """Aggregate total spending per category (used by Gradio BarPlot)."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT category, ROUND(SUM(amount), 2) AS total
            FROM expenses
            GROUP BY category
            ORDER BY total DESC
        """)
        return [dict(row) for row in cursor.fetchall()]


if __name__ == "__main__":
    # Quick smoke test when running: uv run src/database.py
    init_db()
    print(f"Database initialized at: {DB_PATH}")
