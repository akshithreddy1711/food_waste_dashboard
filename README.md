# 📊 Claims Data Management Dashboard  

This project is a **Streamlit-powered dashboard** for managing and analyzing claims, providers, receivers, and food listings.  
It uses **SQLite** as the backend database, with data loaded from CSV files.  

---

## 🚀 Features
- Import data from CSV into a structured SQLite database  
- Manage **Claims**, **Providers**, **Receivers**, and **Food Listings**  
- Interactive dashboard with filters and visualizations  
- Simple local deployment with **Streamlit**  

---

## 🛠 Requirements
All dependencies are listed in `requirements.txt`.  
Install them with:  
```bash
pip install -r requirements.txt
```

---

## 🗄 Database Setup
1. Place your CSV files in the project root folder:
   - `claims_data.csv`  
   - `food_listings_data.csv`  
   - `providers_data.csv`  
   - `receivers_data.csv`  

2. Run the setup script to create and populate the SQLite database:  
   ```bash
   python setup_db.py
   ```

3. This will generate `claims_dashboard.db` with the following tables:
   - `claims`  
   - `food_listings`  
   - `providers`  
   - `receivers`  

---

## ▶️ Running the App
Start the Streamlit application:
```bash
python -m streamlit run app.py
```

The app will open in your browser at:
```
http://localhost:8501
```

---

## 📂 Project Structure
```
.
├── app.py                # Main Streamlit dashboard
├── setup_db.py           # Script to create & load SQLite DB
├── requirements.txt      # Dependencies
├── README.md             # Documentation
├── claims_data.csv
├── food_listings_data.csv
├── providers_data.csv
├── receivers_data.csv
└── claims_dashboard.db   # Created after running setup_db.py
```

---

## 🌐 Deployment
You can deploy this app on:
- **Streamlit Cloud** (easiest)  
- **Heroku / Railway / Render** (with minor tweaks)  
- Any local or cloud VM with Python + SQLite  

---

## 📝 Notes
- Update CSVs → re-run `setup_db.py` to refresh the database  
- Works fully offline (no external DB needed)  
- Designed for extensibility: you can add new tables and dashboards easily  
