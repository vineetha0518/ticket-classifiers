"""
app.py
------
Streamlit frontend for the AI Customer Support Ticket Classifier.

Run with:
    streamlit run app.py
"""

import os

import streamlit as st

from classifier import classify_ticket_safe
from prompt import CATEGORIES, PRIORITIES, SENTIMENTS, DEPARTMENTS
from utils import pretty_json, priority_color, sentiment_emoji

# --------------------------------------------------------------------------
# Page config
# --------------------------------------------------------------------------

st.set_page_config(
    page_title="AI Customer Support Ticket Classifier",
    page_icon="🎫",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------------------------------
# Example tickets (used by the sidebar quick-fill buttons)
# --------------------------------------------------------------------------

EXAMPLE_TICKETS = {
    "💳 Billing issue": (
        "I was charged twice for my monthly subscription this billing cycle. "
        "This is unacceptable and I want a refund for the duplicate charge "
        "immediately."
    ),
    "🔑 Login problem": (
        "I can't log into my account. It keeps saying 'invalid credentials' "
        "even though I reset my password twice. I have an important "
        "presentation tomorrow and need access urgently."
    ),
    "💰 Refund request": (
        "I returned my order two weeks ago and still haven't received my "
        "refund. Can someone please check on this?"
    ),
    "🛠️ Technical issue": (
        "The mobile app crashes every time I try to upload a photo. I'm "
        "using the latest version on Android 14."
    ),
    "✨ Feature request": (
        "It would be great if the app supported dark mode and the ability "
        "to export reports as CSV."
    ),
    "😊 Positive feedback": (
        "Just wanted to say your support team resolved my issue super "
        "fast yesterday. Really appreciate the great service!"
    ),
}

# --------------------------------------------------------------------------
# Session state defaults
# --------------------------------------------------------------------------

if "ticket_text" not in st.session_state:
    st.session_state.ticket_text = ""
if "result" not in st.session_state:
    st.session_state.result = None

# --------------------------------------------------------------------------
# Sidebar
# --------------------------------------------------------------------------

with st.sidebar:
    st.markdown("## 🎫 Ticket Classifier")
    st.markdown(
        "An AI-powered assistant that reads a raw customer support ticket "
        "and turns it into structured, actionable data using **Google "
        "Gemini** and prompt engineering."
    )

    st.markdown("---")
    st.markdown("### 📌 Try an example")
    for label, sample in EXAMPLE_TICKETS.items():
        if st.button(label, use_container_width=True):
            st.session_state.ticket_text = sample
            st.session_state.result = None

    st.markdown("---")
    st.markdown("### 🏷️ Categories")
    st.caption(", ".join(CATEGORIES))

    st.markdown("### 🚦 Priorities")
    st.caption(", ".join(PRIORITIES))

    st.markdown("### 🙂 Sentiments")
    st.caption(", ".join(SENTIMENTS))

    st.markdown("### 🏢 Departments")
    st.caption(", ".join(DEPARTMENTS))

    st.markdown("---")
    st.caption(
        "Built with Streamlit + Google Gemini API. "
        "API key is read from a local `.env` file and never hardcoded."
    )

# --------------------------------------------------------------------------
# Header
# --------------------------------------------------------------------------

st.title("🎫 AI Customer Support Ticket Classifier")
st.markdown(
    "Paste a raw customer support ticket below and let the AI extract its "
    "**category, priority, sentiment, department, and a suggested reply** "
    "— all in structured JSON."
)

st.markdown("")

# --------------------------------------------------------------------------
# Input area
# --------------------------------------------------------------------------

col_input, col_spacer = st.columns([3, 1])

with col_input:
    ticket_text = st.text_area(
        "Support ticket text",
        value=st.session_state.ticket_text,
        height=200,
        placeholder=(
            "e.g. \"My internet has been down for 3 days and nobody from "
            "support has responded to my emails...\""
        ),
        key="ticket_text_area",
    )

btn_col1, btn_col2, btn_col3 = st.columns([1, 1, 4])

with btn_col1:
    analyze_clicked = st.button("🔍 Analyze Ticket", type="primary", use_container_width=True)

with btn_col2:
    clear_clicked = st.button("🗑️ Clear", use_container_width=True)

if clear_clicked:
    st.session_state.ticket_text = ""
    st.session_state.result = None
    st.rerun()

# --------------------------------------------------------------------------
# Analyze action
# --------------------------------------------------------------------------

if analyze_clicked:
    st.session_state.ticket_text = ticket_text
    with st.spinner("🤖 Analyzing ticket with Gemini..."):
        result = classify_ticket_safe(ticket_text)
    st.session_state.result = result

# --------------------------------------------------------------------------
# Output area
# --------------------------------------------------------------------------

result = st.session_state.result

if result is not None:
    st.markdown("---")

    if "error" in result:
        st.error(f"⚠️ {result['error']}")
    else:
        st.markdown("### ✅ Classification Result")

        # Top summary cards
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Category", result.get("category", "—"))
        c2.metric(
            "Priority",
            result.get("priority", "—"),
        )
        c3.metric(
            "Sentiment",
            f"{result.get('sentiment', '—')} {sentiment_emoji(result.get('sentiment', ''))}",
        )
        c4.metric("Confidence", result.get("confidence", "—"))

        pcolor = priority_color(result.get("priority", ""))
        st.markdown(
            f"""
            <div style="padding:10px 16px;border-radius:8px;
                        background-color:{pcolor}22;border-left:6px solid {pcolor};
                        margin-bottom: 12px;">
                <b>Suggested Department:</b> {result.get('department', '—')}
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("**📝 Summary**")
        st.info(result.get("summary", "—"))

        st.markdown("**💬 Suggested Response**")
        st.success(result.get("response", "—"))

        st.markdown("**📦 Raw JSON**")
        json_str = pretty_json(result)
        st.code(json_str, language="json")

        st.download_button(
            "📋 Copy / Download Output (JSON)",
            data=json_str,
            file_name="ticket_classification.json",
            mime="application/json",
            use_container_width=False,
        )

# --------------------------------------------------------------------------
# Footer
# --------------------------------------------------------------------------

st.markdown("---")
st.caption(
    "AI Customer Support Ticket Classifier · Built with Streamlit & Google "
    "Gemini API · For internship / portfolio demonstration purposes."
)
api_key = os.getenv("GOOGLE_API_KEY")