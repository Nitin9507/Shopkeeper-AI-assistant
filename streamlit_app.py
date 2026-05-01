import streamlit as st
from retail_agent import RetailAgent
import re

st.set_page_config(page_title="Retail AI Assistant", layout="wide")

@st.cache_resource
def load_agent():
    return RetailAgent()

agent = load_agent()

st.title("🛍️ Retail AI Assistant")
st.markdown("Chat with **Personal Shopper** (recommendations) or **Customer Support**! Examples: 'recommend modest under $200', 'return order O0001', 'recommend like order O0001'")

# Chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        role_prefix = message["role"].split(" (")[0] if " (" in message["role"] else message["role"]
        st.markdown(f"**{role_prefix}:** {message['content']}")

# Chat input
if prompt := st.chat_input("Your query..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Agent response
    with st.chat_message("assistant"):
        intent, action, params = agent.classify_intent(prompt)
        role_full = agent.roles[intent.split('_')[0]]
        response = agent.respond(intent, action, params, prompt)
        # Replace \\n with actual newlines for Streamlit
        response_display = re.sub(r'\\\\n', '\n', response)
        st.markdown(response_display)
        st.session_state.messages.append({"role": role_full, "content": response_display})

# Sidebar info
with st.sidebar:
    st.header("How it works")
    st.markdown("""
    - **Data-driven**: Loads 100 products/orders/policy.
    - **Intents**: Shopping (search/similar), Support (order/product/return).
    - **Tools**: Filter stock/sale, policy eval, chains for upsell.
    - **New**: 'recommend like order O0001' → similar tags/size.
    """)
    st.code("""
Examples:
recommend modest size 8 under $200
return order O0001
Recommend like order O0001
""")

