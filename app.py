import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
import hmac
from datetime import datetime
import plotly.express as px

# --- 1. CONFIG & STYLING ---
st.set_page_config(page_title="TUKCU Ushering App", layout="wide", page_icon="⛪")

st.markdown("""
    <style>
    .main-header { text-align: center; color: #1E3A8A; font-weight: bold; }
    .footer-line { border-top: 2px solid #1E3A8A; margin-top: 50px; padding-top: 20px; }
    </style>
    """, unsafe_allow_html=True)


# --- 2. PRIVATE ACCESS LOGIC ---
def check_password():
    def password_entered():
        if hmac.compare_digest(st.session_state["password"], "TUKCU_USHER_2026"):
            st.session_state["password_correct"] = True
            del st.session_state["password"]
        else:
            st.session_state["password_correct"] = False

    if st.session_state.get("password_correct", False):
        return True

    st.markdown("<h1 class='main-header'>⛪ TUKCU USHERING FAMILY</h1>", unsafe_allow_html=True)
    st.text_input("Enter Usher Access Key to continue:", type="password", on_change=password_entered, key="password")
    if "password_correct" in st.session_state:
        st.error("🚫 Invalid Key. Please contact the Head Usher.")
    return False


# Only run the app if password is correct
if check_password():

    # --- 3. DATABASE CONNECTION ---
    conn = st.connection("gsheets", type=GSheetsConnection)

    # noinspection PyBroadException
    try:
        df = conn.read(worksheet="Attendance", ttl=0)
    except Exception as e:
        # This catches the error specifically and lets the app continue
        # by creating a fresh empty table if the sheet isn't found.
        df = pd.DataFrame(columns=["Timestamp", "Full Name", "Mobile Number", "Residence", "Year of Study"])

    # --- 4. HEADER ---
    st.markdown("<h2 class='main-header'>[THE TECHNICAL UNIVERSITY OF KENYA CHRISTIAN UNION]</h2>",
                unsafe_allow_html=True)
    st.markdown("<h3 class='main-header'>|| [USHERING FAMILY] || [SUNDAY SERVICE ATTENDANCE SHEET]</h3>",
                unsafe_allow_html=True)

    now = datetime.now()
    st.info(f"📅 {now.strftime('%A, %d %B %Y')} | 🕒 {now.strftime('%H:%M:%S')}")

    # --- 5. DATA CAPTURE & AUTOCOMPLETE ---
    st.subheader("📝 Record Attendance")

    # Simple search for autocomplete
    search_query = st.text_input("Search Name or Phone to Autocomplete...")

    # Logic to find existing user
    match = df[df['Full Name'].str.contains(search_query, case=False, na=False) |
               df['Mobile Number'].astype(str).str.contains(search_query, na=False)].head(1)

    with st.form("attendance_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("Full Name", value=match['Full Name'].values[0] if not match.empty else "")
            phone = st.text_input("Mobile Number", value=match['Mobile Number'].values[0] if not match.empty else "")
        with c2:
            res = st.text_input("Residence", value=match['Residence'].values[0] if not match.empty else "")
            yos = st.selectbox("Year of Study",
                               ["1.1", "1.2", "2.1", "2.2", "3.1", "3.2", "4.1", "4.2", "5.1", "5.2", "ASSOCIATE",
                                "VISITOR"])

        submitted = st.form_submit_button("Submit Record")

    if submitted:
        new_row = pd.DataFrame([{
            "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "Full Name": name, "Mobile Number": phone, "Residence": res, "Year of Study": yos
        }])
        updated_df = pd.concat([df, new_row], ignore_index=True)
        conn.update(worksheet="Attendance", data=updated_df)
        st.success(f"✅ Recorded: {name}")
        st.rerun()

    # --- 6. TABS FOR VIEWING & ANALYTICS ---
    tab1, tab2 = st.tabs(["📋 Today's List", "📊 Analytics & Trends"])

    with tab1:
        st.dataframe(df, use_container_width=True)
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Download Full Attendance Sheet", data=csv, file_name=f"TUKCU_Attendance_{now.date()}.csv",
                           mime="text/csv")

        st.markdown("<div class='footer-line'></div>", unsafe_allow_html=True)
        st.markdown(
            f"**Usher on Duty:** ___________________________ &nbsp;&nbsp;&nbsp; **Signature:** ___________________________")

    with tab2:
        if not df.empty:
            df['Date'] = pd.to_datetime(df['Timestamp']).dt.date
            trend = df.groupby('Date').size().reset_index(name='Total')

            st.plotly_chart(px.line(trend, x='Date', y='Total', title="Attendance Trends"), use_container_width=True)

            col_a, col_b = st.columns(2)
            col_a.plotly_chart(px.pie(df, names='Year of Study', title="By Year of Study"))
            col_b.plotly_chart(px.bar(df['Residence'].value_counts(), title="By Residence"))
        else:
            st.write("No data recorded yet.")

    # --- 7. SIDEBAR LINKS ---
    st.sidebar.title("🔗 TUKCU Quick Links")
    st.sidebar.write("🌐 [Email](https://tukenya.ac.ke)")
    st.sidebar.markdown("""
    <a href="mailto:technicaluniversitycu@gmail.com?subject=Inquiry from Attendance App&body=Hello Ushering Team," 
       style="text-decoration:none;">
       📧 Contact via Gmail (Standby)
    </a>
    """, unsafe_allow_html=True)
    st.sidebar.write("📞 +254 757 761 784")
    st.sidebar.markdown(f"""
    - 🎵 [TikTok (@tukcu2)](https://www.tiktok.com/@tukcu2)
    - 𝕏 [X (TUK Christian Union)](https://x.com/TU_Kenya)
    - 📸 [Instagram (tuk_cu)](https://www.instagram.com/tuk_cu)
    - 📺 [YouTube (TUK CU)](https://www.youtube.com/@technicaluniversityofkenya6832)
    - 👥 [Facebook (Tuk CU)](https://www.facebook.com/TUKCU)
    """)