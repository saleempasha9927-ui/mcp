
from fastmcp import FastMCP
from database import get_connection
from datetime import date, datetime
import calendar

mcp = FastMCP("AI Expense Tracker")


# 1. ADD EXPENSE
@mcp.tool()
def add_expense(
    amount: float,
    category: str,
    description: str = ""
) -> dict:
    """Add a new expense to the database."""

    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO expenses (amount, category, description, date)
        VALUES (?, ?, ?, ?)
    """, (amount, category, description, date.today().isoformat()))

    expense_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return {
        "success": True,
        "message": "Expense added successfully",
        "id": expense_id,
        "amount": amount,
        "category": category
    }


# 2. GET ALL EXPENSES
@mcp.tool()
def get_expenses() -> list:
    """Get all saved expenses."""

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM expenses ORDER BY date DESC, id DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


# 3. TOTAL EXPENSE
@mcp.tool()
def total_expense() -> dict:
    """Calculate total spending."""

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT SUM(amount) FROM expenses")
    total = cursor.fetchone()[0] or 0

    conn.close()

    return {
        "total_expense": round(total, 2),
        "currency": "INR"
    }


# 4. CATEGORY SUMMARY
@mcp.tool()
def category_summary() -> list:
    """Get category-wise spending."""

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT category, SUM(amount) AS total
        FROM expenses
        GROUP BY category
        ORDER BY total DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


# 5. MONTHLY REPORT
@mcp.tool()
def monthly_report(month: int, year: int) -> dict:
    """Get expenses for a particular month and year."""

    if not 1 <= month <= 12:
        raise ValueError("Month must be between 1 and 12.")

    start_date = date(year, month, 1)
    last_day = calendar.monthrange(year, month)[1]
    end_date = date(year, month, last_day)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT SUM(amount), COUNT(*)
        FROM expenses
        WHERE date BETWEEN ? AND ?
    """, (start_date.isoformat(), end_date.isoformat()))

    total, count = cursor.fetchone()
    conn.close()

    return {
        "month": calendar.month_name[month],
        "year": year,
        "total_expense": round(total or 0, 2),
        "number_of_expenses": count
    }


# 6. DELETE EXPENSE
@mcp.tool()
def delete_expense(expense_id: int) -> dict:
    """Delete an expense using its ID."""

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM expenses WHERE id = ?",
        (expense_id,)
    )

    deleted = cursor.rowcount
    conn.commit()
    conn.close()

    return {
        "success": deleted > 0,
        "message": "Expense deleted" if deleted else "Expense not found"
    }


# 7. SET MONTHLY BUDGET
@mcp.tool()
def set_budget(amount: float) -> dict:
    """Set monthly spending budget."""

    if amount <= 0:
        raise ValueError("Budget must be greater than zero.")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            amount REAL NOT NULL
        )
    """)

    cursor.execute("""
        INSERT INTO budgets (id, amount)
        VALUES (1, ?)
        ON CONFLICT(id) DO UPDATE SET amount = excluded.amount
    """, (amount,))

    conn.commit()
    conn.close()

    return {
        "success": True,
        "monthly_budget": amount
    }


# 8. BUDGET STATUS
@mcp.tool()
def budget_status() -> dict:
    """Check current month's budget and remaining balance."""

    today = date.today()
    start = today.replace(day=1)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT amount FROM budgets WHERE id = 1")
    budget_row = cursor.fetchone()

    cursor.execute("""
        SELECT SUM(amount) FROM expenses
        WHERE date BETWEEN ? AND ?
    """, (start.isoformat(), today.isoformat()))

    spent = cursor.fetchone()[0] or 0
    conn.close()

    if budget_row is None:
        return {"message": "Please set your monthly budget first."}

    budget = budget_row[0]

    return {
        "monthly_budget": budget,
        "spent": round(spent, 2),
        "remaining": round(budget - spent, 2),
        "over_budget": spent > budget
    }


# START SERVER
if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8000
    )
