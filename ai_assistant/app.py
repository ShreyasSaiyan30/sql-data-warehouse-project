import os
import re
import sqlite3
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

DB_PATH = "sales_warehouse.db"

SCHEMA_PROMPT = """
You are an expert SQLite data analyst. Convert the user's question into a single, valid SQLite SELECT query.
Use ONLY the tables and columns listed below:

1. fact_sales
   - order_number, product_key, customer_key, order_date, shipping_date, due_date, sales_amount, quantity, price
2. dim_customers
   - customer_key, customer_id, customer_number, first_name, last_name, country, marital_status, gender, birthdate, create_date
3. dim_products
   - product_key, product_id, product_number, product_name, category_id, category, subcategory, maintenance, cost, product_line, start_date

Relationships:
- fact_sales.customer_key = dim_customers.customer_key
- fact_sales.product_key = dim_products.product_key

Rules:
- Return ONLY the raw SQL query. No markdown code blocks, no backticks, no explanations.
- Only generate SELECT queries.
"""

def is_safe_sql(query: str) -> bool:
    forbidden = r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|REPLACE|CREATE|PRAGMA)\b"
    cleaned = query.strip().upper()
    return cleaned.startswith("SELECT") and not re.search(forbidden, cleaned)

def generate_sql(question: str) -> str:
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=f"{SCHEMA_PROMPT}\n\nUser Question: {question}"
    )
    sql = response.text.strip()
    sql = re.sub(r"^```sql\s*|```$", "", sql, flags=re.IGNORECASE | re.MULTILINE).strip()
    return sql

def run_query(sql: str) -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(sql, conn)

st.set_page_config(page_title="AI Sales SQL Assistant", layout="centered")
st.title("AI Sales SQL Assistant")
st.write("Ask business questions in plain English about your Gold layer star schema (`fact_sales`, `dim_customers`, `dim_products`).")

question = st.text_input("Enter your question:", placeholder="e.g., Which top 5 products generated the highest total sales?")

if st.button("Ask AI") and question:
    with st.spinner("Generating SQL and querying database..."):
        sql_query = generate_sql(question)
        st.subheader("Generated SQL Query")
        st.code(sql_query, language="sql")

        if not is_safe_sql(sql_query):
            st.error("Blocked: For security, only read-only SELECT queries are allowed.")
        else:
            try:
                df = run_query(sql_query)
                st.subheader("Query Results")
                st.dataframe(df, use_container_width=True)
            except Exception as e:
                st.error(f"SQL execution error: {e}")