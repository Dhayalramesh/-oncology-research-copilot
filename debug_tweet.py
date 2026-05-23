import streamlit as st
from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv('GROQ_API_KEY'))

st.title("Tweet Button Debug")

# Simulate a paper
paper = {
    "title": "KRAS G12C Resistance in NSCLC",
    "abstract": "KRAS G12C mutations occur in 13% of NSCLC patients. Resistance develops via secondary mutations at codons G12D, G13C, and Q61H. This study identifies novel combination therapies.",
    "id": "12345"
}

st.write("### Test Paper:")
st.write(f"**Title:** {paper['title']}")
st.write(f"**Abstract:** {paper['abstract'][:100]}...")

# Test 1: Simple button
st.write("---")
st.write("### Test 1: Simple Button")
if st.button("Test 1 - Generate Tweet", key="test1"):
    st.write("Button clicked! Generating...")
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": f"Write a tweet about: {paper['title']}"}],
            max_tokens=100
        )
        tweet = response.choices[0].message.content
        st.success("Tweet generated!")
        st.text_area("Tweet:", tweet, height=100)
    except Exception as e:
        st.error(f"Error: {e}")

# Test 2: With session state
st.write("---")
st.write("### Test 2: With Session State")
if st.button("Test 2 - Generate Tweet", key="test2"):
    st.write("Button clicked! Generating...")
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": f"Write a tweet about: {paper['title']}. {paper['abstract'][:200]}"}],
            max_tokens=100
        )
        st.session_state['debug_tweet'] = response.choices[0].message.content
        st.success("Tweet saved to session state!")
    except Exception as e:
        st.session_state['debug_tweet'] = f"Error: {e}"

if 'debug_tweet' in st.session_state:
    st.write("### Stored Tweet:")
    st.text_area("Copy this:", st.session_state['debug_tweet'], height=100)

# Test 3: Your exact function
st.write("---")
st.write("### Test 3: Using Your Exact Function")
def generate_tweet(abstract, title):
    prompt = f"Write a 1-sentence tweet about this cancer research. Title: {title}. Abstract: {abstract[:300]}"
    try:
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=150
        )
        return completion.choices[0].message.content.strip()
    except Exception as e:
        return f"Error: {str(e)}"

if st.button("Test 3 - Generate with your function", key="test3"):
    st.write("Button clicked! Running your function...")
    result = generate_tweet(paper['abstract'], paper['title'])
    st.session_state['test3_result'] = result
    st.success("Done!")

if 'test3_result' in st.session_state:
    st.write("### Result:")
    st.write(st.session_state['test3_result'])

st.write("---")
st.write("### Debug Info:")
st.write(f"API Key loaded: {bool(os.getenv('GROQ_API_KEY'))}")
st.write(f"Client initialized: {client is not None}")
