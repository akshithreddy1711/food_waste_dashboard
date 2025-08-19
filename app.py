#!/usr/bin/env python
# coding: utf-8

# In[1]:


import sqlite3
import pandas as pd
import streamlit as st
from datetime import date, datetime


# In[2]:


DB_FP = "foodshare.db"
st.set_page_config(page_title="FoodShare – Donations & Claims", layout="wide")


# In[3]:


# ---------- Helpers ----------
@st.cache_resource
def get_conn():
    conn = sqlite3.connect(DB_FP, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def run_query(sql, params=None):
    conn = get_conn()
    cur = conn.cursor()
    if params:
        cur.execute(sql, params)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description] if cur.description else []
        return pd.DataFrame(rows, columns=cols)
    else:
        return pd.read_sql_query(sql, conn)

def exec_query(sql, params=None):
    conn = get_conn()
    cur = conn.cursor()
    if params:
        cur.execute(sql, params)
    else:
        cur.execute(sql)
    conn.commit()

def ensure_tables():
    schema = """
    PRAGMA foreign_keys = ON;
    CREATE TABLE IF NOT EXISTS providers (
        Provider_ID INTEGER PRIMARY KEY,
        Name TEXT,
        Type TEXT,
        Address TEXT,
        City TEXT,
        Contact TEXT
    );
    CREATE TABLE IF NOT EXISTS receivers (
        Receiver_ID INTEGER PRIMARY KEY,
        Name TEXT,
        Type TEXT,
        City TEXT,
        Contact TEXT
    );
    CREATE TABLE IF NOT EXISTS food_listings (
        Food_ID INTEGER PRIMARY KEY,
        Food_Name TEXT,
        Quantity INTEGER,
        Expiry_Date DATE,
        Provider_ID INTEGER,
        Provider_Type TEXT,
        Location TEXT,
        Food_Type TEXT,
        Meal_Type TEXT,
        FOREIGN KEY (Provider_ID) REFERENCES providers(Provider_ID) ON DELETE SET NULL ON UPDATE CASCADE
    );
    CREATE TABLE IF NOT EXISTS claims (
        Claim_ID INTEGER PRIMARY KEY,
        Food_ID INTEGER,
        Receiver_ID INTEGER,
        Status TEXT CHECK (Status IN ('Pending','Completed','Cancelled','Canceled')),
        Timestamp DATETIME,
        FOREIGN KEY (Food_ID) REFERENCES food_listings(Food_ID) ON DELETE SET NULL ON UPDATE CASCADE,
        FOREIGN KEY (Receiver_ID) REFERENCES receivers(Receiver_ID) ON DELETE SET NULL ON UPDATE CASCADE
    );
    CREATE INDEX IF NOT EXISTS idx_food_location ON food_listings(Location);
    CREATE INDEX IF NOT EXISTS idx_food_provider ON food_listings(Provider_ID);
    CREATE INDEX IF NOT EXISTS idx_claims_food ON claims(Food_ID);
    CREATE INDEX IF NOT EXISTS idx_claims_receiver ON claims(Receiver_ID);
    """
    conn = get_conn()
    conn.executescript(schema)
ensure_tables()

st.title("🍽️ FoodShare: Donations • Listings • Claims")
st.write("SQL-powered insights, CRUD, and filtering for food donations and claims.")


# In[4]:


# ---------- Sidebar Filters ----------
conn = get_conn()
cities = [r[0] for r in conn.execute("SELECT DISTINCT City FROM providers UNION SELECT DISTINCT Location FROM food_listings ORDER BY 1;")]
providers = [r[0] for r in conn.execute("SELECT DISTINCT Name FROM providers ORDER BY 1;")]
food_types = [r[0] for r in conn.execute("SELECT DISTINCT Food_Type FROM food_listings ORDER BY 1;")]
meal_types = [r[0] for r in conn.execute("SELECT DISTINCT Meal_Type FROM food_listings ORDER BY 1;")]

st.sidebar.header("Filters")
f_city = st.sidebar.multiselect("City", cities, default=[])
f_provider = st.sidebar.multiselect("Provider", providers, default=[])
f_food_type = st.sidebar.multiselect("Food Type", food_types, default=[])
f_meal_type = st.sidebar.multiselect("Meal Type", meal_types, default=[])

def build_where():
    clauses, params = [], []
    if f_city:
        placeholders = ",".join(["?"]*len(f_city))
        clauses.append(f"(p.City IN ({placeholders}) OR f.Location IN ({placeholders}))")
        params.extend(f_city + f_city)
    if f_provider:
        placeholders = ",".join(["?"]*len(f_provider))
        clauses.append(f"p.Name IN ({placeholders})")
        params.extend(f_provider)
    if f_food_type:
        placeholders = ",".join(["?"]*len(f_food_type))
        clauses.append(f"f.Food_Type IN ({placeholders})")
        params.extend(f_food_type)
    if f_meal_type:
        placeholders = ",".join(["?"]*len(f_meal_type))
        clauses.append(f"f.Meal_Type IN ({placeholders})")
        params.extend(f_meal_type)
    if clauses:
        return "WHERE " + " AND ".join(clauses), params
    return "", []

# ---------- Tabs ----------
tab1, tab2, tab3, tab4, tab5 = st.tabs(["Overview", "Browse Listings", "Queries & Reports", "CRUD", "Contacts"])

with tab1:
    st.subheader("Quick EDA")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Providers", run_query("SELECT COUNT(*) as n FROM providers")["n"][0])
    c2.metric("Receivers", run_query("SELECT COUNT(*) as n FROM receivers")["n"][0])
    c3.metric("Food Listings", run_query("SELECT COUNT(*) as n FROM food_listings")["n"][0])
    c4.metric("Claims", run_query("SELECT COUNT(*) as n FROM claims")["n"][0])

    st.markdown("##### Total Quantity Available")
    st.dataframe(run_query("SELECT SUM(COALESCE(Quantity,0)) AS Total_Quantity FROM food_listings;"))

    st.markdown("##### Listings by City")
    st.dataframe(run_query("SELECT Location AS City, COUNT(*) AS Listings FROM food_listings GROUP BY Location ORDER BY Listings DESC;"))

    st.markdown("##### Most Common Food Types")
    st.dataframe(run_query("SELECT Food_Type, COUNT(*) AS Listings FROM food_listings GROUP BY Food_Type ORDER BY Listings DESC;"))

with tab2:
    st.subheader("Browse Available Food")
    where_sql, where_params = build_where()
    sql = f"""
    SELECT f.Food_ID, f.Food_Name, f.Quantity, f.Expiry_Date,
           p.Name AS Provider, p.City, f.Location, f.Food_Type, f.Meal_Type, p.Contact
    FROM food_listings f
    LEFT JOIN providers p ON f.Provider_ID = p.Provider_ID
    {where_sql}
    ORDER BY DATE(f.Expiry_Date) ASC
    """
    st.dataframe(run_query(sql, where_params if where_params else None), use_container_width=True)

with tab3:
    st.subheader("Key SQL Reports (15+)")
    query_defs = [
        ("Providers & Receivers by City", """
            WITH p AS (SELECT City, Provider_ID FROM providers),
                 r AS (SELECT City, Receiver_ID FROM receivers),
                 cities AS (
                   SELECT City FROM p
                   UNION
                   SELECT City FROM r
                 )
            SELECT c.City,
                   (SELECT COUNT(DISTINCT Provider_ID) FROM p WHERE p.City = c.City) AS Providers,
                   (SELECT COUNT(DISTINCT Receiver_ID) FROM r WHERE r.City = c.City) AS Receivers
            FROM cities c
            ORDER BY c.City;
        """),
        ("Top Provider Types by Total Quantity", """
            SELECT Provider_Type, SUM(COALESCE(Quantity,0)) AS Total_Quantity
            FROM food_listings
            GROUP BY Provider_Type
            ORDER BY Total_Quantity DESC;
        """),
        ("Top Receivers by Number of Claims", """
            SELECT r.Receiver_ID, r.Name, r.Type, r.City, COUNT(c.Claim_ID) AS Claims_Count
            FROM receivers r
            LEFT JOIN claims c ON r.Receiver_ID = c.Receiver_ID
            GROUP BY r.Receiver_ID, r.Name, r.Type, r.City
            ORDER BY Claims_Count DESC;
        """),
        ("Total Quantity Available", "SELECT SUM(COALESCE(Quantity,0)) AS Total_Quantity FROM food_listings;"),
        ("City with Most Listings", """
            SELECT Location AS City, COUNT(Food_ID) AS Listings
            FROM food_listings
            GROUP BY Location
            ORDER BY Listings DESC;
        """),
        ("Most Common Food Types", """
            SELECT Food_Type, COUNT(*) AS Listings
            FROM food_listings
            GROUP BY Food_Type
            ORDER BY Listings DESC;
        """),
        ("Claims per Food Item", """
            SELECT f.Food_ID, f.Food_Name, COUNT(c.Claim_ID) AS Claims_Count
            FROM food_listings f
            LEFT JOIN claims c ON f.Food_ID = c.Food_ID
            GROUP BY f.Food_ID, f.Food_Name
            ORDER BY Claims_Count DESC, f.Food_ID;
        """),
        ("Provider with Most Successful Claims", """
            SELECT p.Provider_ID, p.Name, COUNT(*) AS Successful_Claims
            FROM claims c
            JOIN food_listings f ON c.Food_ID = f.Food_ID
            JOIN providers p ON f.Provider_ID = p.Provider_ID
            WHERE LOWER(COALESCE(c.Status,'')) IN ('completed')
            GROUP BY p.Provider_ID, p.Name
            ORDER BY Successful_Claims DESC;
        """),
        ("Claim Status Breakdown (%)", """
            SELECT Status, COUNT(*) AS Count, 
                   ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM claims), 2) AS Percentage
            FROM claims
            GROUP BY Status
            ORDER BY Count DESC;
        """),
        ("Avg Quantity Claimed per Receiver (Completed)", """
            SELECT r.Receiver_ID, r.Name,
                   ROUND(AVG(qty.Claimed_Quantity), 2) AS Avg_Claimed_Qty
            FROM receivers r
            JOIN (
                SELECT c.Receiver_ID, COALESCE(f.Quantity,0) AS Claimed_Quantity
                FROM claims c
                JOIN food_listings f ON c.Food_ID = f.Food_ID
                WHERE LOWER(COALESCE(c.Status,'')) IN ('completed')
            ) qty ON r.Receiver_ID = qty.Receiver_ID
            GROUP BY r.Receiver_ID, r.Name
            ORDER BY Avg_Claimed_Qty DESC;
        """),
        ("Most Claimed Meal Type (Completed)", """
            SELECT f.Meal_Type, COUNT(*) AS Claims_Count
            FROM claims c
            JOIN food_listings f ON c.Food_ID = f.Food_ID
            WHERE LOWER(COALESCE(c.Status,'')) IN ('completed')
            GROUP BY f.Meal_Type
            ORDER BY Claims_Count DESC;
        """),
        ("Total Quantity Donated by Provider", """
            SELECT p.Provider_ID, p.Name, SUM(COALESCE(f.Quantity,0)) AS Total_Donated_Quantity
            FROM providers p
            LEFT JOIN food_listings f ON p.Provider_ID = f.Provider_ID
            GROUP BY p.Provider_ID, p.Name
            ORDER BY Total_Donated_Quantity DESC;
        """),
        ("Wastage by Expiry Bucket", """
            SELECT 
              CASE 
                WHEN DATE(Expiry_Date) < DATE('now') THEN 'Expired'
                WHEN DATE(Expiry_Date) >= DATE('now') THEN 'Not Expired'
                ELSE 'Unknown'
              END AS Expiry_Bucket,
              COUNT(*) AS Items
            FROM food_listings
            GROUP BY Expiry_Bucket
            ORDER BY Items DESC;
        """),
        ("Potential Wastage by City (Expired & Unclaimed)", """
            WITH expired AS (
              SELECT f.Food_ID, f.Location
              FROM food_listings f
              WHERE DATE(f.Expiry_Date) < DATE('now')
            ),
            claimed_completed AS (
              SELECT DISTINCT Food_ID
              FROM claims
              WHERE LOWER(COALESCE(Status,'')) IN ('completed')
            )
            SELECT e.Location AS City, COUNT(*) AS Potential_Wasted_Items
            FROM expired e
            LEFT JOIN claimed_completed cc ON e.Food_ID = cc.Food_ID
            WHERE cc.Food_ID IS NULL
            GROUP BY e.Location
            ORDER BY Potential_Wasted_Items DESC;
        """),
        ("Listings by Provider • City • Food Type", """
            SELECT p.City, p.Name AS Provider, f.Food_Type, COUNT(*) AS Listings
            FROM food_listings f
            JOIN providers p ON f.Provider_ID = p.Provider_ID
            GROUP BY p.City, p.Name, f.Food_Type
            ORDER BY Listings DESC;
        """),
        ("Claims Time Series (Daily)", """
            SELECT DATE(Timestamp) AS Claim_Date, COUNT(*) AS Claims
            FROM claims
            GROUP BY DATE(Timestamp)
            ORDER BY Claim_Date;
        """),
        ("Top Cities by Completed Claims", """
            SELECT f.Location AS City, COUNT(*) AS Completed_Claims
            FROM claims c
            JOIN food_listings f ON c.Food_ID = f.Food_ID
            WHERE LOWER(COALESCE(c.Status,'')) IN ('completed')
            GROUP BY f.Location
            ORDER BY Completed_Claims DESC;
        """),
    ]
    for title, sql in query_defs:
        st.markdown(f"**{title}**")
        st.dataframe(run_query(sql), use_container_width=True)
        st.markdown("---")

with tab4:
    st.subheader("CRUD Operations")
    crud_tabs = st.tabs(["Providers", "Receivers", "Food Listings", "Claims"])

    # Providers CRUD
    with crud_tabs[0]:
        st.markdown("**Create / Update Provider**")
        with st.form("provider_form"):
            pid = st.number_input("Provider_ID (leave 0 to auto-generate if not existing)", min_value=0, step=1)
            name = st.text_input("Name")
            ptype = st.text_input("Type")
            addr = st.text_input("Address")
            pcity = st.text_input("City")
            contact = st.text_input("Contact")
            submit = st.form_submit_button("Save Provider")
        if submit:
            if pid == 0:
                exec_query("INSERT INTO providers (Name, Type, Address, City, Contact) VALUES (?,?,?,?,?);",
                           (name, ptype, addr, pcity, contact))
                st.success("Provider inserted.")
            else:
                exists = run_query("SELECT 1 FROM providers WHERE Provider_ID = ?;", (pid,))
                if exists.empty:
                    exec_query("INSERT INTO providers (Provider_ID, Name, Type, Address, City, Contact) VALUES (?,?,?,?,?,?);",
                               (int(pid), name, ptype, addr, pcity, contact))
                    st.success("Provider inserted with given ID.")
                else:
                    exec_query("UPDATE providers SET Name=?, Type=?, Address=?, City=?, Contact=? WHERE Provider_ID=?;",
                               (name, ptype, addr, pcity, contact, int(pid)))
                    st.success("Provider updated.")
        st.markdown("**Delete Provider**")
        del_pid = st.number_input("Provider_ID to delete", min_value=0, step=1, key="del_pid")
        if st.button("Delete Provider"):
            exec_query("DELETE FROM providers WHERE Provider_ID = ?;", (int(del_pid),))
            st.warning("Provider deleted (if existed).")
        st.dataframe(run_query("SELECT * FROM providers ORDER BY Provider_ID;"), use_container_width=True)

    # Receivers CRUD
    with crud_tabs[1]:
        st.markdown("**Create / Update Receiver**")
        with st.form("receiver_form"):
            rid = st.number_input("Receiver_ID (leave 0 to auto-generate if not existing)", min_value=0, step=1)
            rname = st.text_input("Name", key="rname")
            rtype = st.text_input("Type", key="rtype")
            rcity = st.text_input("City", key="rcity")
            rcontact = st.text_input("Contact", key="rcontact")
            rsubmit = st.form_submit_button("Save Receiver")
        if rsubmit:
            if rid == 0:
                exec_query("INSERT INTO receivers (Name, Type, City, Contact) VALUES (?,?,?,?);",
                           (rname, rtype, rcity, rcontact))
                st.success("Receiver inserted.")
            else:
                exists = run_query("SELECT 1 FROM receivers WHERE Receiver_ID = ?;", (rid,))
                if exists.empty:
                    exec_query("INSERT INTO receivers (Receiver_ID, Name, Type, City, Contact) VALUES (?,?,?,?,?);",
                               (int(rid), rname, rtype, rcity, rcontact))
                    st.success("Receiver inserted with given ID.")
                else:
                    exec_query("UPDATE receivers SET Name=?, Type=?, City=?, Contact=? WHERE Receiver_ID=?;",
                               (rname, rtype, rcity, rcontact, int(rid)))
                    st.success("Receiver updated.")
        st.markdown("**Delete Receiver**")
        del_rid = st.number_input("Receiver_ID to delete", min_value=0, step=1, key="del_rid")
        if st.button("Delete Receiver"):
            exec_query("DELETE FROM receivers WHERE Receiver_ID = ?;", (int(del_rid),))
            st.warning("Receiver deleted (if existed).")
        st.dataframe(run_query("SELECT * FROM receivers ORDER BY Receiver_ID;"), use_container_width=True)

    # Food Listings CRUD
    with crud_tabs[2]:
        st.markdown("**Create / Update Food Listing**")
        with st.form("food_form"):
            fid = st.number_input("Food_ID (leave 0 to auto-generate if not existing)", min_value=0, step=1)
            fname = st.text_input("Food_Name")
            qty = st.number_input("Quantity", min_value=0, step=1)
            exp = st.date_input("Expiry_Date", value=date.today())
            fpid = st.number_input("Provider_ID (must exist in providers or leave 0)", min_value=0, step=1)
            ptype = st.text_input("Provider_Type")
            loc = st.text_input("Location")
            ftype = st.text_input("Food_Type")
            mtype = st.text_input("Meal_Type")
            fsubmit = st.form_submit_button("Save Food")
        if fsubmit:
            if fid == 0:
                exec_query("""INSERT INTO food_listings 
                    (Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type, Location, Food_Type, Meal_Type) 
                    VALUES (?,?,?,?,?,?,?,?);""",
                    (fname, int(qty), str(exp), int(fpid) if fpid != 0 else None, ptype, loc, ftype, mtype))
                st.success("Food listing inserted.")
            else:
                exists = run_query("SELECT 1 FROM food_listings WHERE Food_ID = ?;", (fid,))
                if exists.empty:
                    exec_query("""INSERT INTO food_listings 
                        (Food_ID, Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type, Location, Food_Type, Meal_Type) 
                        VALUES (?,?,?,?,?,?,?,?,?);""",
                        (int(fid), fname, int(qty), str(exp), int(fpid) if fpid != 0 else None, ptype, loc, ftype, mtype))
                    st.success("Food listing inserted with given ID.")
                else:
                    exec_query("""UPDATE food_listings 
                        SET Food_Name=?, Quantity=?, Expiry_Date=?, Provider_ID=?, Provider_Type=?, Location=?, Food_Type=?, Meal_Type=?
                        WHERE Food_ID=?;""",
                        (fname, int(qty), str(exp), int(fpid) if fpid != 0 else None, ptype, loc, ftype, mtype, int(fid)))
                    st.success("Food listing updated.")
        st.markdown("**Delete Food Listing**")
        del_fid = st.number_input("Food_ID to delete", min_value=0, step=1, key="del_fid")
        if st.button("Delete Food"):
            exec_query("DELETE FROM food_listings WHERE Food_ID = ?;", (int(del_fid),))
            st.warning("Food listing deleted (if existed).")
        st.dataframe(run_query("SELECT * FROM food_listings ORDER BY DATE(Expiry_Date) ASC;"), use_container_width=True)

    # Claims CRUD
    with crud_tabs[3]:
        st.markdown("**Create / Update Claim**")
        with st.form("claim_form"):
            cid = st.number_input("Claim_ID (leave 0 to auto-generate if not existing)", min_value=0, step=1)
            cfid = st.number_input("Food_ID (must exist in food_listings or leave 0)", min_value=0, step=1)
            crid = st.number_input("Receiver_ID (must exist in receivers or leave 0)", min_value=0, step=1)
            status = st.selectbox("Status", ["Pending","Completed","Cancelled"])
            ts = st.text_input("Timestamp (YYYY-MM-DD HH:MM:SS)", value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            csubmit = st.form_submit_button("Save Claim")
        if csubmit:
            if cid == 0:
                exec_query("""INSERT INTO claims (Food_ID, Receiver_ID, Status, Timestamp)
                              VALUES (?,?,?,?);""",
                           (int(cfid) if cfid != 0 else None, int(crid) if crid != 0 else None, status, ts))
                st.success("Claim inserted.")
            else:
                exists = run_query("SELECT 1 FROM claims WHERE Claim_ID = ?;", (cid,))
                if exists.empty:
                    exec_query("""INSERT INTO claims (Claim_ID, Food_ID, Receiver_ID, Status, Timestamp)
                                  VALUES (?,?,?,?,?);""",
                               (int(cid), int(cfid) if cfid != 0 else None, int(crid) if crid != 0 else None, status, ts))
                    st.success("Claim inserted with given ID.")
                else:
                    exec_query("""UPDATE claims SET Food_ID=?, Receiver_ID=?, Status=?, Timestamp=?
                                  WHERE Claim_ID=?;""",
                               (int(cfid) if cfid != 0 else None, int(crid) if crid != 0 else None, status, ts, int(cid)))
                    st.success("Claim updated.")
        st.markdown("**Delete Claim**")
        del_cid = st.number_input("Claim_ID to delete", min_value=0, step=1, key="del_cid")
        if st.button("Delete Claim"):
            exec_query("DELETE FROM claims WHERE Claim_ID = ?;", (int(del_cid),))
            st.warning("Claim deleted (if existed).")
        st.dataframe(run_query("SELECT * FROM claims ORDER BY Timestamp DESC;"), use_container_width=True)

with tab5:
    st.subheader("Contacts")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Providers**")
        where_sql = ""
        params = []
        if f_city:
            placeholders = ",".join(["?"]*len(f_city))
            where_sql = f"WHERE City IN ({placeholders})"
            params = f_city
        st.dataframe(run_query(f"SELECT Provider_ID, Name, Type, City, Contact FROM providers {where_sql} ORDER BY Name;",
                               params if params else None), use_container_width=True)
    with col2:
        st.markdown("**Receivers**")
        where_sql = ""
        params = []
        if f_city:
            placeholders = ",".join(["?"]*len(f_city))
            where_sql = f"WHERE City IN ({placeholders})"
            params = f_city
        st.dataframe(run_query(f"SELECT Receiver_ID, Name, Type, City, Contact FROM receivers {where_sql} ORDER BY Name;",
                               params if params else None), use_container_width=True)

st.caption("© FoodShare demo • SQLite + Streamlit • CRUD + 15 SQL reports")


# In[ ]:




