import streamlit as st
from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv('GROQ_API_KEY'))

st.title("Tweet Generator Test")

abstract = st.text_area("Paste an abstract:", height=150)
title = st.text_input("Paper title:", "Test Paper")

if st.button("Generate Tweet"):
    if abstract:
        with st.spinner("Generating..."):
            try:
                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",  # NEW MODEL
                    messages=[{"role": "user", "content": f"Write a 1-sentence tweet about: {title}. {abstract[:200]}"}],
                    max_tokens=150
                )
                tweet = response.choices[0].message.content.strip()
                st.success("Tweet generated!")
                st.text_area("Your tweet:", tweet, height=100)
            except Exception as e:
                st.error(f"Error: {e}")
    else:
        st.warning("Please paste an abstract")

# Add a test abstract button
if st.button("Load Test Abstract"):
    st.session_state['test_abstract'] = "KRAS G12C mutations occur in 13% of NSCLC patients. Resistance develops via secondary mutations. This study identifies novel combination therapies."
    st.rerun()

if 'test_abstract' in st.session_state:
    st.text_area("Loaded Abstract:", st.session_state['test_abstract'], height=100)
