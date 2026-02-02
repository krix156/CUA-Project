
from datetime import date, timedelta
from flask import Flask, render_template


app = Flask(__name__)

def generate_inventory():
    today = date.today()
    def d(days): return (today + timedelta(days=days)).isoformat()
    return [
        {"name": "Sodium Chloride", "lot": "NaCl-001", "qty": 2, "unit": "kg", "expiry": d(3)},
        {"name": "Ethanol 95%",     "lot": "EtOH-123", "qty": 5, "unit": "L",  "expiry": d(15)},
        {"name": "Tris Buffer",     "lot": "TRIS-042", "qty": 1, "unit": "L",  "expiry": d(6)},
        {"name": "Acetone",         "lot": "ACE-777",  "qty": 1, "unit": "L",  "expiry": d(-2)},
        {"name": "PBS Tablets",     "lot": "PBS-555",  "qty": 3, "unit": "box","expiry": d(120)},
    ]

@app.route("/")
def index():
    items = generate_inventory()
    return render_template("index.html", items=items)

if __name__ == "__main__":
    print("[Flask] starting on http://127.0.0.1:5000/ ...")
    app.run(debug=True)
