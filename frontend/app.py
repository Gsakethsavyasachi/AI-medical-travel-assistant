import streamlit as st

st.set_page_config(
    page_title="AI Medical Travel Assistant",
    page_icon="🏥",
    layout="wide"
)

st.title("🏥 AI Medical Travel Assistant")

st.write(
    "An AI-powered platform for medical travel assistance, "
    "hospital discovery, medical document understanding, "
    "translation, and healthcare navigation."
)

st.divider()

st.subheader("How can we help you?")

col1, col2, col3 = st.columns(3)

with col1:
    st.button("🤖 AI Assistant", use_container_width=True)
    st.button("📄 Scan Medical Report", use_container_width=True)

with col2:
    st.button("🏥 Find Hospital", use_container_width=True)
    st.button("💰 Treatment Cost", use_container_width=True)

with col3:
    st.button("🌍 Translation", use_container_width=True)
    st.button("🚑 Emergency", use_container_width=True)

st.divider()

st.info(
    "⚠️ This application provides healthcare information and navigation "
    "support. It does not replace a qualified healthcare professional "
    "or provide a medical diagnosis."
)