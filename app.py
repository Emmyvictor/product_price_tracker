import sqlite3
from flask import Flask, render_template, request, redirect, url_for, g, flash
from flask_wtf import FlaskForm
from wtforms import StringField, FloatField, SelectField, SubmitField
from wtforms.validators import DataRequired

# ----------------------
# Flask App Setup
# ----------------------
app = Flask(__name__)
app.config["SECRET_KEY"] = "supersecretkey"  # for forms/flash
DATABASE = "commodities.db"


# ----------------------
# Database Helpers
# ----------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row  # dictionary-style rows
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Run schema.sql to initialize database"""
    with app.app_context():
        db = get_db()
        with open("schema.sql", "r") as f:
            db.executescript(f.read())
        db.commit()


# ----------------------
# Flask-WTF Forms
# ----------------------
class CommodityForm(FlaskForm):
    name = StringField("Commodity Name", validators=[DataRequired()])
    category = StringField("Category")
    submit = SubmitField("Add Commodity")


class VendorForm(FlaskForm):
    name = StringField("Vendor Name", validators=[DataRequired()])
    location = StringField("Location", validators=[DataRequired()])
    submit = SubmitField("Add Vendor")


class PriceForm(FlaskForm):
    commodity_id = SelectField("Commodity", coerce=int, validators=[DataRequired()])
    vendor_id = SelectField("Vendor", coerce=int, validators=[DataRequired()])
    price = FloatField("Price", validators=[DataRequired()])
    submit = SubmitField("Add Price")


# ----------------------
# Routes
# ----------------------


# Homepage - show latest prices
@app.route("/")
def index():
    db = get_db()
    prices = db.execute(
        """
        SELECT p.id, p.commodity_id, c.name AS commodity, v.name AS vendor, 
               v.location, p.price, p.date_added
        FROM prices p
        JOIN commodities c ON p.commodity_id = c.id
        JOIN vendors v ON p.vendor_id = v.id
        ORDER BY p.date_added DESC
    """
    ).fetchall()
    return render_template("index.html", prices=prices)


# Commodity detail with price history
@app.route("/commodity/<int:commodity_id>")
def commodity_detail(commodity_id):
    db = get_db()
    commodity = db.execute(
        "SELECT * FROM commodities WHERE id = ?", (commodity_id,)
    ).fetchone()
    history = db.execute(
        """SELECT v.name AS vendor, v.location, p.price, p.date_added
           FROM prices p
           JOIN vendors v ON p.vendor_id = v.id
           WHERE p.commodity_id = ?
           ORDER BY p.date_added DESC""",
        (commodity_id,),
    ).fetchall()
    return render_template("commodity.html", commodity=commodity, history=history)


# Compare prices across vendors for a commodity
@app.route("/compare/<int:commodity_id>")
def compare_prices(commodity_id):
    db = get_db()
    commodity = db.execute(
        "SELECT * FROM commodities WHERE id = ?", (commodity_id,)
    ).fetchone()
    vendors = db.execute(
        """SELECT v.name, v.location, p.price, MAX(p.date_added) as last_update
           FROM prices p
           JOIN vendors v ON p.vendor_id = v.id
           WHERE p.commodity_id = ?
           GROUP BY v.id
           ORDER BY p.price ASC""",
        (commodity_id,),
    ).fetchall()
    return render_template("compare.html", commodity=commodity, vendors=vendors)


# ----------------------
# Admin Routes
# ----------------------


@app.route("/admin")
def admin_dashboard():
    return render_template("admin/dashboard.html")


@app.route("/admin/add-commodity", methods=["GET", "POST"])
def add_commodity():
    form = CommodityForm()
    if form.validate_on_submit():
        db = get_db()
        db.execute(
            "INSERT INTO commodities (name, category) VALUES (?, ?)",
            (form.name.data, form.category.data),
        )
        db.commit()
        flash("✅ Commodity added successfully!", "success")
        return redirect(url_for("admin_dashboard"))
    return render_template("admin/add_commodity.html", form=form)


@app.route("/admin/add-vendor", methods=["GET", "POST"])
def add_vendor():
    form = VendorForm()
    if form.validate_on_submit():
        db = get_db()
        db.execute(
            "INSERT INTO vendors (name, location) VALUES (?, ?)",
            (form.name.data, form.location.data),
        )
        db.commit()
        flash("✅ Vendor added successfully!", "success")
        return redirect(url_for("admin_dashboard"))
    return render_template("admin/add_vendor.html", form=form)


@app.route("/admin/add-price", methods=["GET", "POST"])
def add_price():
    db = get_db()
    form = PriceForm()

    # Populate dropdowns before validation
    commodities = db.execute("SELECT id, name FROM commodities").fetchall()
    vendors = db.execute("SELECT id, name, location FROM vendors").fetchall()
    form.commodity_id.choices = [(c["id"], c["name"]) for c in commodities]
    form.vendor_id.choices = [
        (v["id"], f"{v['name']} - {v['location']}") for v in vendors
    ]

    if request.method == "POST":
        if form.validate_on_submit():
            try:
                db.execute(
                    "INSERT INTO prices (commodity_id, vendor_id, price) VALUES (?, ?, ?)",
                    (form.commodity_id.data, form.vendor_id.data, form.price.data),
                )
                db.commit()
                flash("✅ Price added successfully!", "success")
                return redirect(url_for("admin_dashboard"))
            except Exception as e:
                flash(f"❌ Error adding price: {e}", "danger")
        else:
            flash("⚠️ Please correct the errors in the form.", "warning")

    return render_template("admin/add_price.html", form=form)


# ----------------------
# Run App
# ----------------------
if __name__ == "__main__":
    # Uncomment this line the very first time to initialize DB
    # init_db()
    app.run(debug=True)
