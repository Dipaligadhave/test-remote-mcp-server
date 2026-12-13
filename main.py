
from fastmcp import FastMCP
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")

CATEGORIES_PATH="C:/expense-tracker-mcp-server/categories.json"


mcp = FastMCP("ExpenseTracker")


# Initialize database
def init_db():
    with sqlite3.connect(DB_PATH) as c:

        c.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL DEFAULT '',
                amount REAL NOT NULL DEFAULT 0,
                category TEXT NOT NULL DEFAULT '',
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
        """)

        # Check existing table columns
        cur = c.execute("PRAGMA table_info(expenses)")
        existing_columns = [row[1] for row in cur.fetchall()]

        # Add missing columns to an existing database
        migrations = {
            "date": "TEXT NOT NULL DEFAULT ''",
            "amount": "REAL NOT NULL DEFAULT 0",
            "category": "TEXT NOT NULL DEFAULT ''",
            "subcategory": "TEXT DEFAULT ''",
            "note": "TEXT DEFAULT ''"
        }

        for column, definition in migrations.items():
            if column not in existing_columns:
                c.execute(
                    f"ALTER TABLE expenses ADD COLUMN {column} {definition}"
                )


init_db()


# Add expense
@mcp.tool()
def add_expense(date, amount, category, subcategory="", note=""):
    """Add a new expense entry to the database."""

    with sqlite3.connect(DB_PATH) as c:

        cur = c.execute(
            """
            INSERT INTO expenses
            (date, amount, category, subcategory, note)
            VALUES (?, ?, ?, ?, ?)
            """,
            (date, amount, category, subcategory, note)
        )

        return {
            "status": "ok",
            "id": cur.lastrowid
        }


# List expenses
# List expenses
@mcp.tool()
def list_expenses(start_date, end_date):
    """List all expense entries from the database."""

    with sqlite3.connect(DB_PATH) as c:

        cur = c.execute("""
            SELECT id, date, amount, category, subcategory, note
            FROM expenses
            WHERE date BETWEEN ? AND ?
            ORDER BY id ASC
        """,
        (start_date, end_date)
        )

        cols = [d[0] for d in cur.description]

        return [
            dict(zip(cols, row))
            for row in cur.fetchall()
        ]
# Summarize expenses
@mcp.tool()
def summerize(start_date, end_date, category=None):
    '''summarize expenses by category within an inclusive date range.'''
    with sqlite3.connect(DB_PATH) as c:
        query=(
            """
            SELECT category , SUM(amount) as total_amount
            from expenses
            where date BETWEEN ? AND ?
            """
        )
        params=[start_date, end_date]

        if category:
            query+=" AND category = ? "
            params.append(category)

        query += "GROUP BY category ORDER BY category ASC"

        cur=c.execute(query, params)
        cols=[d[0] for d in cur.fetchall()]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

@mcp.resource("expense://categories", mime_type="application/json")
def categories():
    # Read fresh each time so you can edit the file without restarting
    with open(CATEGORIES_PATH, "R", encoding="utf-8")as f:
        return f.read()


# Start the server
if __name__=="__main__":
    mcp.run(transport="http", host="0.0.0.0", port =8000)