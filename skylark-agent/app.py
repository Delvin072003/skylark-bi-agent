import streamlit as st
from agent import run_agent
from datetime import datetime

st.set_page_config(
    page_title="Skylark Drones — BI Agent",
    page_icon="🚁",
    layout="centered"
)

st.title("🚁 Skylark Drones BI Agent")
st.caption("Ask anything about your pipeline, work orders, revenue, or sector performance.")

# Init chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Leadership update button
if st.button("📊 Generate Leadership Update"):
    prompt = "Generate a full leadership update with pipeline health, operations summary, and key flags."
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.spinner("Generating leadership update..."):
        response = run_agent(prompt, st.session_state.messages[:-1])
    st.session_state.messages.append({"role": "assistant", "content": response})

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Chat input
if prompt := st.chat_input("e.g. How's our pipeline for the energy sector this quarter?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Querying Monday.com..."):
            response = run_agent(prompt, st.session_state.messages[:-1])
        st.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})
