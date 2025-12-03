from flask import Flask, render_template, request
import pandas as pd
# Removed 'requests'
import os
from dotenv import load_dotenv

# NEW IMPORT for the official SDK
from google import genai 

# Load environment variables
load_dotenv()

# Debug print to confirm API key is loaded
print("LOADED KEY:", os.getenv("GEMINI_API_KEY"))

app = Flask(__name__)

# ================================
# LOAD CSV (Unchanged)
# ================================
data = pd.read_csv("data/superstore_sales.csv")
data["Order Date"] = pd.to_datetime(data["Order Date"])

# Dropdown lists
categories = sorted(data["Category"].unique())
subcategories = sorted(data["Sub-Category"].unique())
regions = sorted(data["Region"].unique())
segments = sorted(data["Segment"].unique())

queries = [
    "Total Sales and Profit",
    "Average Discount",
    "Top 5 Products"
]

# ================================
# RUN QUERY (Unchanged)
# ================================
def run_query(cat, subcat, region, segment, query):
    df = data.copy()

    if cat != "All":
        df = df[df["Category"] == cat]
    if subcat != "All":
        df = df[df["Sub-Category"] == subcat]
    if region != "All":
        df = df[df["Region"] == region]
    if segment != "All":
        df = df[df["Segment"] == segment]

    if df.empty:
        return "<p>No matching records found.</p>"

    if query == "Total Sales and Profit":
        total_sales = df["Sales"].sum()
        total_profit = df["Profit"].sum()
        return f"""
        <table class='result-table'>
            <tr><th>Total Sales</th><th>Total Profit</th></tr>
            <tr><td>{total_sales:.2f}</td><td>{total_profit:.2f}</td></tr>
        </table>
        """

    elif query == "Average Discount":
        avg = df["Discount"].mean()
        return f"<p>Average Discount: {avg:.2f}</p>"

    elif query == "Top 5 Products":
        top = df.groupby("Product Name")["Sales"].sum().nlargest(5)
        html = "<ul>"
        for item, sales in top.items():
            html += f"<li>{item}: ${sales:.2f}</li>"
        html += "</ul>"
        return html

    return "<p>No query selected.</p>"

# ================================
# AI RECOMMENDATIONS (FIXED with SDK)
# ================================
def get_recommendations(text):
    # The SDK automatically checks os.getenv("GEMINI_API_KEY")
    if not os.getenv("GEMINI_API_KEY"):
        print("❌ No API key found in .env")
        return ["No API key found"]

    try:
        # Initialize the client
        client = genai.Client()

        print("\n🚀 SENDING REQUEST TO GEMINI (using SDK)…")

        # Make the call using the recommended SDK method
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=text
        )
        
        # Extract the text and split into lines
        output = response.text
        return output.split("\n")[:3]

    except Exception as e:
        print("❌ AI ERROR:", e)
        # The SDK often gives much clearer error messages now
        return [f"AI request failed: {e}"]

# ================================
# FLASK ROUTE (Unchanged)
# ================================
@app.route("/", methods=["GET", "POST"])
def index():
    result = ""
    recs = []

    sel_cat = "All"
    sel_subcat = "All"
    sel_region = "All"
    sel_segment = "All"
    sel_query = "Total Sales and Profit"

    if request.method == "POST":
        print("\n✅ FORM SUBMITTED")

        sel_cat = request.form["category"]
        sel_subcat = request.form["subcategory"]
        sel_region = request.form["region"]
        sel_segment = request.form["segment"]
        sel_query = request.form["query"]

        # Run the main data query
        result = run_query(sel_cat, sel_subcat, sel_region, sel_segment, sel_query)

        # AI Recommendations
        recs = get_recommendations("Sales Summary:\n" + result)

    return render_template(
        "index.html",
        categories=categories,
        subcategories=subcategories,
        regions=regions,
        segments=segments,
        queries=queries,
        result_html=result,
        recommendations=recs,
        selected_category=sel_cat,
        selected_subcategory=sel_subcat,
        selected_region=sel_region,
        selected_segment=sel_segment,
        selected_query=sel_query
    )

# ================================
# RUN APP (Unchanged)
# ================================
if __name__ == "__main__":
    app.run(debug=True)