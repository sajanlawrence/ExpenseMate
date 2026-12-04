from typing import Any, Dict, Literal, Optional
from src import database

# Strict category enum so the LLM never invents inconsistent category names
ExpenseCategory = Literal[
    "Food",
    "Transport",
    "Bills",
    "Shopping",
    "Groceries",
    "Entertainment",
    "Health",
    "Travel",
    "Other",
]


def log_expense(
    amount: float,
    category: ExpenseCategory,
    expense_date: str,
    merchant: str = "",
    note: str = "",
    currency: str = "INR",
) -> Dict[str, Any]:
    """Log a new personal expense into the database.

    Args:
        amount: The numeric cost of the expense (must be greater than 0).
        category: The expense category. Must be one of the allowed categories.
        expense_date: The date of the expense in YYYY-MM-DD format.
        merchant: Name of the store, restaurant, or service (e.g., "Swiggy", "Uber").
        note: Short description or context of what was purchased.
        currency: Three-letter currency code, defaulting to "INR".

    Returns:
        Confirmation dictionary containing the saved expense ID, details, and monthly category spending status.
    """
    if amount <= 0:
        return {"status": "error", "message": "Amount must be greater than 0."}

    result = database.insert_expense(
        amount=round(amount, 2),
        category=category,
        expense_date=expense_date,
        merchant=merchant,
        note=note,
        currency=currency.upper(),
    )

    # Add a helpful budget alert flag if the user has set a limit for this category
    limit = result.get("monthly_category_limit")
    spent = result.get("monthly_category_spent", 0)
    budget_status = "No budget set for this category."
    if limit:
        pct = round((spent / limit) * 100, 1)
        budget_status = f"Spent {spent} / {limit} ({pct}%) for {category} this month."

    return {
        "status": "success",
        "logged": result,
        "budget_status": budget_status,
    }


def get_expenses(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[ExpenseCategory] = None,
) -> Dict[str, Any]:
    """Query logged expenses and calculate the exact total amount spent.

    Args:
        start_date: Optional start date filter (inclusive) in YYYY-MM-DD format.
        end_date: Optional end date filter (inclusive) in YYYY-MM-DD format.
        category: Optional category filter to narrow down results.

    Returns:
        Dictionary containing total_amount, transaction count, and matching expense items.
    """
    return database.query_expenses(
        start_date=start_date,
        end_date=end_date,
        category=category,
    )


def delete_expense(expense_id: Optional[int] = None) -> Dict[str, Any]:
    """Delete an expense entry. Use this when the user wants to undo or remove a mistake.

    Args:
        expense_id: The specific ID of the expense to delete. Leave empty (None) to delete the most recently logged expense.

    Returns:
        Dictionary confirming whether the record was deleted and showing the removed entry.
    """
    return database.delete_expense(expense_id=expense_id)


def set_category_budget(
    category: ExpenseCategory,
    monthly_limit: float,
) -> Dict[str, Any]:
    """Set or update a monthly spending budget cap for a specific category.

    Args:
        category: The expense category to cap.
        monthly_limit: Maximum monthly budget amount.

    Returns:
        Confirmation dictionary with the saved category and monthly limit.
    """
    if monthly_limit <= 0:
        return {"status": "error", "message": "Monthly limit must be greater than 0."}

    saved = database.set_budget(category=category, monthly_limit=round(monthly_limit, 2))
    return {"status": "success", **saved}


# List of tools to pass directly to Gemini's GenerateContentConfig
ALL_TOOLS = [
    log_expense,
    get_expenses,
    delete_expense,
    set_category_budget,
]
