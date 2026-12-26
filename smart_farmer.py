"""Smart Farmer Assistant (PF Project) - run: python -m streamlit run smart_farmer.py"""
import copy
import json
import math
from datetime import date
from pathlib import Path

import streamlit as st

DATA_FILE = Path(__file__).with_name("farm_records.json")

# Dictionary (nested): har crop ki details. Water = andazan mm per week (sample)
CROPS = {
    "Wheat (Gandum)": {"season": "Rabi", "soil": "Loamy", "water": 25, "tip": "Sow in November."},
    "Rice (Chawal)": {"season": "Kharif", "soil": "Clay", "water": 60, "tip": "Needs standing water at early stages."},
    "Cotton (Kapas)": {"season": "Kharif", "soil": "Loamy", "water": 35, "tip": "Check for pests often."},
    "Sugarcane (Ganna)": {"season": "Kharif", "soil": "Clay", "water": 50, "tip": "Long duration crop."},
    "Maize (Makai)": {"season": "Kharif", "soil": "Sandy", "water": 30, "tip": "Avoid waterlogging."},
    "Chickpea (Chana)": {"season": "Rabi", "soil": "Sandy", "water": 15, "tip": "Needs little water."},
}
SYMPTOMS = {
    "yellow leaves": "Possible nitrogen shortage, overwatering or disease.",
    "brown spots": "Possible fungal or bacterial disease.",
    "holes in leaves": "Possible insect attack.",
    "wilting": "Possible water shortage or root problem.",
    "stunted growth": "Possible poor soil or nutrient shortage.",
}
WEATHER = {  # Sample / Demo Data: (temperature C, rainfall mm, humidity %)
    "Dera Ghazi Khan": (21, 0, 45),
    "Multan": (20, 0, 50),
    "Lahore": (18, 2, 65),
    "Karachi": (27, 0, 55),
}


# ---------- File handling + exception handling ----------
def load_records():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        DATA_FILE.replace(DATA_FILE.with_suffix(".bak"))
        st.warning("Record file was damaged. A backup (.bak) was made.")
        return []


def save_record(kind, details):
    records = load_records()
    records.append({"date": str(date.today()), "type": kind,
                    "farmer": st.session_state.farmer.get("name", "Guest"),
                    "details": details})
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(records, file, indent=2)
    print("Saved:", kind, details)  # Output: terminal mein print
    st.success("Record saved.")


def to_positive_number(text):
    """Invalid input par None return karta hai."""
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) and number > 0 else None


def recursive_total(amounts):  # Recursion
    if not amounts:
        return 0
    return amounts[0] + recursive_total(amounts[1:])


# ---------- Modules ----------
def register():
    with st.form("register"):
        name = st.text_input("Farmer name")
        city = st.text_input("City")
        acres = st.text_input("Farm size (acres)")
        submitted = st.form_submit_button("Register")
    if submitted:
        size = to_positive_number(acres)  # float
        is_valid = bool(name.strip() and city.strip() and size)  # Boolean
        if is_valid:
            st.session_state.farmer = {"name": name.strip().title(),
                                       "city": city.strip().title(), "acres": size}
            save_record("Registration", st.session_state.farmer)
        else:
            st.error("Enter a name, a city and a farm size above 0.")


def crop_info():
    query = st.text_input("Search crop by name").strip().lower()  # Strings
    matches = [name for name in CROPS if query in name.lower()]  # Searching
    if not matches:
        st.info("No crop found. Try another name.")
    for name in sorted(matches):  # For loop + sorting
        info = CROPS[name]
        with st.expander(name):
            st.write(f"Season: {info['season']} | Soil: {info['soil']}")
            st.write(info["tip"])

    st.subheader("Smart crop suggestion")
    soil = st.selectbox("Soil type", ["Loamy", "Clay", "Sandy"])
    season = st.selectbox("Season", ["Rabi", "Kharif"])
    water = st.selectbox("Water available", ["Low", "Medium", "High"])
    limit = {"Low": 25, "Medium": 40, "High": 100}[water]
    good = [n for n, i in CROPS.items()
            if i["soil"] == soil and i["season"] == season and i["water"] <= limit]
    if good:
        st.success("Suggested: " + ", ".join(good))
    else:
        st.info("No sample crop matches these conditions.")


def crop_checker():
    crop = st.selectbox("Crop", list(CROPS))
    chosen = st.multiselect("Select symptoms", list(SYMPTOMS))
    if st.button("Check problem"):
        if not chosen:
            st.error("Select at least one symptom.")
            return
        for symptom in chosen:
            st.write(f"**{symptom.title()}**: {SYMPTOMS[symptom]}")
        st.warning("Preliminary guidance only. Consult a local agriculture officer.")
        save_record("Crop check", {"crop": crop, "symptoms": chosen})


def weather():
    city = st.selectbox("City", list(WEATHER))
    temp, rain, humidity = WEATHER[city]
    st.caption("Sample / Demo Data")
    col1, col2, col3 = st.columns(3)
    col1.metric("Temperature", f"{temp} °C")
    col2.metric("Rainfall", f"{rain} mm")
    col3.metric("Humidity", f"{humidity} %")
    if temp >= 35:
        st.warning("Alert: high heat. Check soil moisture.")
    elif rain > 0:
        st.info("Alert: rain expected. You may delay irrigation.")
    else:
        st.success("No alerts.")


def water_management():
    crop = st.selectbox("Crop", list(CROPS))
    default = str(st.session_state.farmer.get("acres", ""))
    text = st.text_input("Field size (acres)", default)
    weeks = st.slider("Number of weeks", 1, 12, 4)
    if st.button("Estimate water"):
        acres = to_positive_number(text)
        if acres is None:
            st.error("Field size must be a number above 0.")
            return
        weekly = CROPS[crop]["water"] * acres * 4047  # 1 mm on 1 acre = 4047 L
        schedule, week = {}, 1
        while week <= weeks:  # While loop
            schedule[f"Week {week:02d}"] = weekly
            week += 1
        st.metric("Total estimate (litres)", f"{weekly * weeks:,.0f}")
        st.bar_chart(schedule)
        st.caption("Estimate only. Actual need depends on soil, weather and crop stage.")
        save_record("Water", {"crop": crop, "litres": round(weekly * weeks)})


def fertilizer():
    crop = st.selectbox("Crop", list(CROPS))
    condition = st.radio("Soil condition", ["Weak", "Normal", "Waterlogged"])
    if condition == "Weak":
        advice = "Organic matter and a soil test are recommended."
    elif condition == "Normal":
        advice = "Follow a balanced nutrient plan based on a soil test."
    else:
        advice = "Improve drainage before applying fertilizer."
    st.info(f"{crop}: {advice}")
    st.caption("Ask a local expert for exact dosage.")


def expenses():
    with st.form("expense", clear_on_submit=True):
        category = st.selectbox("Category", ["Seed", "Fertilizer", "Irrigation", "Labour"])
        amount = st.number_input("Amount (Rs)", min_value=0.0, step=500.0)
        when = st.date_input("Date")
        added = st.form_submit_button("Add expense")
    if added:
        if amount > 0:
            item = {"category": category, "amount": amount, "date": str(when)}
            st.session_state.expenses.append(item)
            save_record("Expense", item)
        else:
            st.error("Amount must be above 0.")
    if st.session_state.expenses:
        key = st.radio("Sort by", ["amount", "date"], horizontal=True)
        data = copy.deepcopy(st.session_state.expenses)  # Deep copy: original safe
        data.sort(key=lambda item: item[key])
        st.table(data)
        total = recursive_total([item["amount"] for item in data])
        st.metric("Total cost (Rs)", f"{total:,.0f}")
        st.write(f"Average expense: Rs {total / len(data):,.0f}")


def reports():
    records = load_records()
    if not records:
        st.info("No records yet. Register a farmer first.")
        return
    word = st.text_input("Search by farmer or record type").strip().lower()
    found = [r for r in records
             if word in r["farmer"].lower() or word in r["type"].lower()]
    report = "SMART FARMER REPORT\n"
    for record in reversed(found):  # Nested loops
        report += f"\n{record['date']} | {record['farmer']} | {record['type']}\n"
        for key, value in record["details"].items():
            report += f"  {key}: {value}\n"
    st.text(report)
    shallow = copy.copy(found)  # Shallow copy: nayi list, andar wahi dictionaries
    st.caption(f"Records shown: {len(shallow)}")
    st.download_button("Download report", report, "farmer_report.txt")


# ---------- Look: tasveer aur rang ----------
def pexels(number):  # free photos from pexels.com
    return (f"https://images.pexels.com/photos/{number}/pexels-photo-{number}.jpeg"
            "?auto=compress&cs=tinysrgb&w=1200")


CSS = """<style>
html {font-size:18px;}
.stApp {background:linear-gradient(rgba(250,247,238,0.90), rgba(250,247,238,0.93)),
 url("BACKGROUND") center/cover fixed; color:#1f2d24;}
[data-testid="stHeader"] {background:transparent;}
[data-testid="stSidebar"] {background:#143d2b; border-right:4px solid #c9a227;}
[data-testid="stSidebar"] * {color:#f7f3e3 !important;}
[data-testid="stSidebar"] label p {font-size:1.05rem;}
h2, h3 {font-family:Georgia,serif; color:#143d2b !important;}
h2 {border-bottom:3px solid #c9a227; padding-bottom:6px;}
.hero {background:#143d2b; color:#f7f3e3; text-align:center; padding:1.5rem;
 border-radius:10px; border-bottom:5px solid #c9a227; margin-bottom:1rem;}
.hero b {display:block; font:bold 2.2rem Georgia,serif;}
[data-testid="stImage"] img {height:210px; object-fit:cover; border-radius:8px;
 border:3px solid #c9a227;}
[data-testid="stForm"], [data-testid="stMetric"] {background:white; padding:16px;
 border:1px solid #c9a227; border-radius:10px;}
.stButton button, .stFormSubmitButton button {background:#143d2b; color:white;
 border:1px solid #c9a227; border-radius:6px; padding:0.5rem 2rem;}
</style>""".replace("BACKGROUND", pexels(11987205))
HERO = """<div class="hero"><b>Smart Farmer Assistant</b>
Farm management: crops, water, expenses and records</div>"""
PHOTOS = [(pexels(32918609), "Sowing seeds, Sargodha"),
          (pexels(35291292), "Spreading fertilizer"),
          (pexels(36826798), "Wheat field, Pakistan")]
ICONS = {"Farmer Registration": "👨‍🌾", "Crop Information": "🌱",
         "Crop Problem Checker": "🔍", "Weather": "🌦️", "Water Management": "💧",
         "Fertilizer": "🧪", "Expense Calculator": "💰", "History / Reports": "📋"}


# ---------- Main program ----------
st.set_page_config(page_title="Smart Farmer Assistant", page_icon="🌾")
st.session_state.setdefault("farmer", {})
st.session_state.setdefault("expenses", [])

MENU = {"Farmer Registration": register, "Crop Information": crop_info,
        "Crop Problem Checker": crop_checker, "Weather": weather,
        "Water Management": water_management, "Fertilizer": fertilizer,
        "Expense Calculator": expenses, "History / Reports": reports}

st.markdown(CSS, unsafe_allow_html=True)
st.markdown(HERO, unsafe_allow_html=True)
for column, (url, caption) in zip(st.columns(3), PHOTOS):
    column.image(url, caption=caption)
choice = st.sidebar.radio("Main menu", list(MENU) + ["Exit"])
farmer_name = st.session_state.farmer.get("name")
if farmer_name:
    st.sidebar.write(f"Welcome, {farmer_name}")

if choice == "Exit":
    st.success("Thank you! You can now close this tab.")
    st.stop()
st.header(f"{ICONS[choice]} {choice}")
MENU[choice]()
