from __future__ import annotations

import os

import requests
import streamlit as st

API_BASE_URL = os.getenv("AGENTPLANE_API_BASE_URL", "http://localhost:8000")

st.set_page_config(page_title="AgentPlane Dashboard", layout="wide")
st.title("AgentPlane")

health = requests.get(f"{API_BASE_URL}/health", timeout=5).json()
st.metric("API status", health["status"])
st.metric("Database", health["database"])

agents = requests.get(f"{API_BASE_URL}/agents", timeout=5).json()
st.subheader("Agents")
st.dataframe(agents, use_container_width=True)

tools = requests.get(f"{API_BASE_URL}/tools", timeout=5).json()
st.subheader("Governed tools")
st.dataframe(tools, use_container_width=True)
