# Frido Pricing Builder (Django)

A web app that replicates the **GT/MT Pricing Calibration** Excel model. It loads
every product from the **COGS** workbook and lets you adjust the cost & margin
**percentages** to see selling prices recalculate instantly.

- Products, Category (col A), Subcategory (col C) and **COGS (col G)** come from `COGS 15 Jun.xlsx`.
- Column **G** is used as the full base cost ("Total cost for Gross Profit").
- **Weight (kg)** is *volumetric weight*, sourced first from `Item Master -LBH.xlsx` (matched
  by family name with an **accessory guard** so covers/cases don't inherit a base product's
  weight), and the remaining gaps filled from `Product_Master ... .csv` (its *Volumetric weight*
  column). **401 of 451** products now carry a weight; the rest default to 0 and are editable.
  Open a row's **⋯** drawer to see which family a weight came from. (Weights line up with the
  original calibration sheet, e.g. AeroMesh chair = 79.39 kg.)
- **GST % is per-product**, mapped from `Product_Master ... .csv` (its *GST Rate %* column).
  Only the two brackets **5%** and **18%** are used; anything else (or unmapped) defaults to
  **18%**. Result: 167 products at 5%, 284 at 18%. GST is an editable column in the table
  (not a global lever) and each product's Offer Price uses its own rate.
- **Variant de-duplication:** SKUs that share the **same Subcategory and COGS** are merged
  into a single row. The original 1,530 COGS lines become **451 priced products**; each row
  shows a `×N` badge for how many SKUs it represents.
- Cost/margin **percentage levers** (EBITDA, logistics rate, and the advanced OPEX %s) are
  global sliders; **EBITDA %, Weight, GST % and MRP** are editable per row (the per-row EBITDA
  column sits just after CM2 and pins that product to its own margin).
- **Export CSV** exports only the **selected** products (falls back to the current view if
  none are selected); it includes the per-product EBITDA %.
- **Apply rates to selected products:** tick the checkbox on any rows (or the header box to
  select all visible), then in the blue action bar click **Apply current rates to selected** —
  those products get *pinned* to whatever the sliders currently show, marked with a `★ rates`
  badge. They keep those rates even when you move the global sliders afterward. Use **Reset to
  global rates** to un-pin, or **Clear selection** to deselect. Pins are remembered in the browser.

## Pricing formula (per product)

```
Gross cost (for GP) = COGS × (1 + Direct Labour %)
Forward Logistics   = Weight (kg) × Logistics Rate (₹/kg)
Total cost CM1      = Gross cost + Forward Logistics
denominator         = 1 − Selling Incentives% − Travelling% − Employee%
                          − Office% − PG/Finance% − EBITDA%
Estimated SP (ex-GST) = CM1 ÷ denominator
Rounded SP            = round to nearest ₹ (default 10)
Offer Price (incl GST)= Rounded SP × (1 + GST%)
Discount ₹ / %        = MRP − Offer Price   (only when MRP entered)
```

This is identical to the Excel calibration formula (row 18:
`=CM1/(1-DI10-DI11-SUM(DI13:DI15)-EBITDA%)`). Verified to match to the rupee.

Default assumptions (from the workbook): Direct Labour 0% (COGS col G already
includes direct expense), Logistics ₹12/kg, Selling Incentives 2%, Travelling 5%,
Employee 12%, Office 2%, PG/Finance 2%, EBITDA 10%, GST 18%, round to ₹10.

## Setup

```bash
cd pricing_project
python -m venv venv
venv\Scripts\activate          # Windows  (use: source venv/bin/activate on Mac/Linux)
pip install -r requirements.txt

python manage.py migrate
python manage.py load_cogs       # loads the 1,530 products from data/products.json
python manage.py runserver
```

Open http://127.0.0.1:8000/

> The app also works without the DB step — if no products are loaded it reads
> `data/products.json` directly.

### Re-loading from a fresh COGS file

```bash
python manage.py load_cogs --xlsx "C:\path\to\COGS Latest.xlsx"
```
(Expects columns A=Category, B=Product name, C=Subcategory, G=COGS on a "COGS" sheet.)

## Using the app

1. Adjust any percentage on the left — every visible row reprices live.
2. Filter by **Category** / **Subcategory** or search by name.
3. Enter **Weight (kg)** to add forward-logistics cost; enter **MRP** to see discount %.
4. Click **⋯** on a row for the full cost-to-price waterfall.
5. **Export CSV** downloads the current (filtered) priced list.

Your slider settings, weights and MRPs are remembered in the browser.

## Structure

```
pricing_project/
├─ manage.py
├─ requirements.txt
├─ data/products.json              # extracted from COGS (Category, Subcategory, Name, COGS)
├─ pricing_project/                # settings / urls / wsgi
└─ pricing/
   ├─ models.py                    # Product (category, subcategory, name, cogs)
   ├─ views.py                     # index + /api/products/  + DEFAULT_ASSUMPTIONS
   ├─ management/commands/load_cogs.py
   ├─ templates/pricing/index.html
   └─ static/pricing/{css,js}      # style.css, app.js (calculation engine)
```
