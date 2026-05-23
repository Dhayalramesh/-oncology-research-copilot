import streamlit as st
import requests
import xml.etree.ElementTree as ET
import PyPDF2
import pdfplumber
import os
from dotenv import load_dotenv
from pathlib import Path
from groq import Groq

# ============================================
# CONFIGURATION
# ============================================

env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    st.error("⚠️ API Key Missing!")
    st.stop()

client = Groq(api_key=GROQ_API_KEY)

st.set_page_config(page_title="Oncology Research Copilot", page_icon="🔬", layout="wide")

# Custom CSS
st.markdown("""
<style>
    .stMarkdown, .stText, p, div { color: #1e1e1e !important; }
    .stButton > button { background-color: #2c3e50; color: white !important; }
    .summary-box { background-color: #f0f2f6; padding: 15px; border-radius: 10px; margin: 10px 0; }
</style>
""", unsafe_allow_html=True)

st.title("🔬 Oncology Research Copilot")
st.markdown("### AI-powered literature summaries for cancer researchers")
st.markdown("---")

# ============================================
# SIDEBAR
# ============================================

with st.sidebar:
    mode = st.radio("Choose Mode", ["🔍 Search PubMed", "📄 Upload PDF", "💬 Compare Papers", "🎓 Tweet Generator"])
    st.markdown("---")
    st.markdown("**Free for academic use**")
    st.markdown("Powered by Llama 3 70B")
    st.markdown("PubMed Integration")
    st.markdown("---")
    st.caption("⚠️ AI summaries may contain errors. Always verify.")

# ============================================
# HELPER FUNCTIONS
# ============================================

def search_pubmed(query, max_results=5):
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    params = {"db": "pubmed", "term": query, "retmax": max_results, "retmode": "json", "sort": "relevance"}
    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        return response.json().get("esearchresult", {}).get("idlist", [])
    except Exception as e:
        st.error(f"PubMed search failed: {str(e)}")
        return []

def fetch_paper_details(pubmed_id):
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
    params = {"db": "pubmed", "id": pubmed_id, "retmode": "xml"}
    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        root = ET.fromstring(response.content)
        article = root.find(".//Article")
        if article is None:
            return None
            
        title_elem = article.find(".//ArticleTitle")
        title = title_elem.text if title_elem is not None else "No title"
        
        abstract_elem = article.find(".//Abstract/AbstractText")
        if abstract_elem is None:
            abstract_elem = article.find(".//Abstract")
        abstract = "No abstract available"
        if abstract_elem is not None and abstract_elem.text:
            abstract = abstract_elem.text
        
        authors = []
        for author in article.findall(".//Author"):
            last = author.find("LastName")
            first = author.find("ForeName")
            if last is not None:
                name = f"{first.text if first is not None else ''} {last.text}".strip()
                authors.append(name)
        
        author_str = ", ".join(authors[:5])
        if len(authors) > 5:
            author_str += f" et al. ({len(authors)} authors total)"
        
        journal_elem = article.find(".//Journal/Title")
        journal = journal_elem.text if journal_elem is not None else "Unknown journal"
        
        year_elem = article.find(".//PubDate/Year")
        if year_elem is None:
            year_elem = article.find(".//PubDate/MedlineDate")
        year = year_elem.text[:4] if year_elem is not None else "Unknown"
        
        doi_elem = root.find(".//ArticleId[@IdType='doi']")
        doi = doi_elem.text if doi_elem is not None else ""
        
        return {
            "id": pubmed_id,
            "title": title,
            "abstract": abstract,
            "authors": author_str,
            "journal": journal,
            "year": year,
            "doi": doi,
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pubmed_id}/"
        }
    except Exception as e:
        return None

def summarize_with_groq(text, paper_title=""):
    if not text or text == "No abstract available":
        return "No abstract available to summarize."
    
    prompt = f"""Summarize this cancer research paper in 3-4 sentences for a busy researcher.

Title: {paper_title}

Abstract: {text[:2000]}

Provide a concise summary highlighting key findings and clinical relevance."""
    
    try:
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=250
        )
        return completion.choices[0].message.content.strip()
    except Exception as e:
        return f"Summarization error: {str(e)}"

def generate_tweet(abstract, title):
    if not abstract or abstract == "No abstract available":
        return "No abstract available to generate tweet."
    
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

def extract_pdf_text(uploaded_file):
    try:
        pdf_reader = PyPDF2.PdfReader(uploaded_file)
        text = ""
        for page in pdf_reader.pages[:5]:
            page_text = page.extract_text()
            if page_text:
                text += page_text
        
        if not text.strip():
            uploaded_file.seek(0)
            with pdfplumber.open(uploaded_file) as pdf:
                for page in pdf.pages[:5]:
                    text += page.extract_text() or ""
        
        return text[:5000]
    except Exception as e:
        return f"PDF extraction error: {str(e)}"

def compare_papers(paper1, paper2):
    comparison_prompt = f"""Compare these two research papers:

PAPER 1: {paper1.get('title', 'Unknown')}
Abstract: {paper1.get('abstract', '')[:800]}

PAPER 2: {paper2.get('title', 'Unknown')}
Abstract: {paper2.get('abstract', '')[:800]}

Provide a comparison of key findings and clinical relevance."""
    
    try:
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": comparison_prompt}],
            temperature=0.4,
            max_tokens=500
        )
        return completion.choices[0].message.content.strip()
    except Exception as e:
        return f"Comparison error: {str(e)}"

# ============================================
# MODE 1: SEARCH PUBMED
# ============================================

if mode == "🔍 Search PubMed":
    st.markdown("## Search PubMed")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        query = st.text_input("Search query:", placeholder="e.g., KRAS G12C resistance mechanisms")
    with col2:
        max_papers = st.slider("Max Papers", 1, 10, 5)
    
    if st.button("🔍 Search and Summarize", type="primary"):
        if query.strip():
            with st.spinner("Searching PubMed..."):
                paper_ids = search_pubmed(query, max_papers)
                
                if paper_ids:
                    st.success(f"Found {len(paper_ids)} papers. Fetching details...")
                    
                    papers = []
                    for pid in paper_ids:
                        paper = fetch_paper_details(pid)
                        if paper:
                            papers.append(paper)
                    
                    st.session_state['search_papers'] = papers
                    st.session_state['selected_tweet_paper'] = None
                    st.session_state['search_tweet_result'] = None
                    st.rerun()
                else:
                    st.error("No papers found.")
    
    # Display search results
    if 'search_papers' in st.session_state and st.session_state['search_papers']:
        st.markdown("---")
        st.markdown("## 📄 Summaries")
        
        for idx, paper in enumerate(st.session_state['search_papers']):
            with st.expander(f"{idx+1}. {paper['title']} ({paper['year']})"):
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.markdown(f"**Authors:** {paper['authors']}")
                    st.markdown(f"**Journal:** {paper['journal']}")
                    st.markdown(f"**Year:** {paper['year']}")
                    if paper['doi']:
                        st.markdown(f"**DOI:** {paper['doi']}")
                    st.markdown(f"🔗 **[View on PubMed]({paper['url']})**")
                
                with col2:
                    st.markdown("**🤖 AI Summary**")
                    with st.spinner("Summarizing..."):
                        summary = summarize_with_groq(paper['abstract'], paper['title'])
                        st.markdown(f"<div class='summary-box'>{summary}</div>", unsafe_allow_html=True)
                
                st.markdown("**📝 Abstract:**")
                abstract_preview = paper['abstract'][:500] if paper['abstract'] else "No abstract available"
                st.markdown(f"<div class='summary-box'>{abstract_preview}...</div>", unsafe_allow_html=True)
                
                # Tweet button for this paper
                if st.button(f"🐦 Generate Tweet", key=f"search_tweet_btn_{idx}"):
                    st.session_state['selected_tweet_paper'] = idx
                    st.rerun()
        
        # Show tweet result if selected
        if 'selected_tweet_paper' in st.session_state and st.session_state['selected_tweet_paper'] is not None:
            idx = st.session_state['selected_tweet_paper']
            if idx < len(st.session_state['search_papers']):
                paper = st.session_state['search_papers'][idx]
                st.markdown("---")
                st.markdown("## 🐦 Generated Tweet")
                
                if ('search_tweet_result' not in st.session_state or 
                    st.session_state.get('last_tweet_id') != paper['id']):
                    with st.spinner("Generating tweet..."):
                        tweet = generate_tweet(paper['abstract'], paper['title'])
                        st.session_state['search_tweet_result'] = tweet
                        st.session_state['last_tweet_id'] = paper['id']
                
                st.text_area("Copy this to Twitter:", st.session_state['search_tweet_result'], height=100)
                
                if st.button("Clear Tweet"):
                    st.session_state['selected_tweet_paper'] = None
                    st.session_state['search_tweet_result'] = None
                    st.rerun()

# ============================================
# MODE 2: UPLOAD PDF
# ============================================

elif mode == "📄 Upload PDF":
    st.markdown("## Upload Research Paper (PDF)")
    
    uploaded_file = st.file_uploader("Choose a PDF file", type="pdf")
    
    if uploaded_file is not None:
        with st.spinner("Extracting text from PDF..."):
            text = extract_pdf_text(uploaded_file)
        
        st.success("PDF processed successfully!")
        st.session_state['pdf_text'] = text
        st.session_state['pdf_name'] = uploaded_file.name
        
        if st.button("🔬 Generate Summary", type="primary"):
            with st.spinner("AI is analyzing the paper..."):
                summary = summarize_with_groq(text, uploaded_file.name)
                st.session_state['pdf_summary'] = summary
                st.rerun()
        
        if 'pdf_summary' in st.session_state:
            st.markdown("## 📝 AI Summary")
            st.markdown(f"<div class='summary-box'>{st.session_state['pdf_summary']}</div>", unsafe_allow_html=True)
            
            if st.button("🐦 Generate Tweet from PDF"):
                tweet = generate_tweet(text, uploaded_file.name)
                st.session_state['pdf_tweet'] = tweet
                st.rerun()
        
        if 'pdf_tweet' in st.session_state:
            st.markdown("## 🐦 Generated Tweet")
            st.text_area("Copy this:", st.session_state['pdf_tweet'], height=100)

# ============================================
# MODE 3: COMPARE PAPERS
# ============================================

elif mode == "💬 Compare Papers":
    st.markdown("## Compare Two Research Papers")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Paper 1")
        query1 = st.text_input("Search query for Paper 1:", key="query1")
        if st.button("Search Paper 1", key="search1") and query1:
            with st.spinner("Searching..."):
                ids = search_pubmed(query1, 1)
                if ids:
                    paper1 = fetch_paper_details(ids[0])
                    st.session_state['compare_paper1'] = paper1
                    st.success(f"Loaded: {paper1['title'][:50]}...")
    
    with col2:
        st.markdown("### Paper 2")
        query2 = st.text_input("Search query for Paper 2:", key="query2")
        if st.button("Search Paper 2", key="search2") and query2:
            with st.spinner("Searching..."):
                ids = search_pubmed(query2, 1)
                if ids:
                    paper2 = fetch_paper_details(ids[0])
                    st.session_state['compare_paper2'] = paper2
                    st.success(f"Loaded: {paper2['title'][:50]}...")
    
    if 'compare_paper1' in st.session_state and 'compare_paper2' in st.session_state:
        st.markdown("---")
        st.markdown(f"**Paper 1:** {st.session_state['compare_paper1']['title']}")
        st.markdown(f"**Paper 2:** {st.session_state['compare_paper2']['title']}")
        
        if st.button("🔄 Compare Papers", type="primary"):
            with st.spinner("Comparing..."):
                comparison = compare_papers(st.session_state['compare_paper1'], st.session_state['compare_paper2'])
                st.session_state['comparison_result'] = comparison
                st.rerun()
        
        if 'comparison_result' in st.session_state:
            st.markdown("## 📊 Comparison")
            st.markdown(f"<div class='summary-box'>{st.session_state['comparison_result']}</div>", unsafe_allow_html=True)

# ============================================
# MODE 4: TWEET GENERATOR
# ============================================

elif mode == "🎓 Tweet Generator":
    st.markdown("## Generate Twitter Thread from Research")
    
    input_method = st.radio("Choose input method:", ["Paste Abstract", "Search PubMed", "Upload PDF"])
    
    if input_method == "Paste Abstract":
        paper_title = st.text_input("Paper Title:")
        paper_abstract = st.text_area("Abstract:", height=200)
        
        if st.button("Generate Tweet", type="primary") and paper_abstract:
            with st.spinner("Generating..."):
                tweet = generate_tweet(paper_abstract, paper_title)
                st.session_state['manual_tweet'] = tweet
                st.rerun()
        
        if 'manual_tweet' in st.session_state:
            st.text_area("Copy this:", st.session_state['manual_tweet'], height=100)
    
    elif input_method == "Search PubMed":
        query = st.text_input("Search PubMed:")
        if st.button("Search") and query:
            ids = search_pubmed(query, 1)
            if ids:
                paper = fetch_paper_details(ids[0])
                if paper:
                    st.success(f"Found: {paper['title']}")
                    st.session_state['tweet_paper'] = paper
                    st.rerun()
        
        if 'tweet_paper' in st.session_state:
            st.markdown(f"**Title:** {st.session_state['tweet_paper']['title']}")
            if st.button("Generate Tweet from Paper"):
                tweet = generate_tweet(st.session_state['tweet_paper']['abstract'], st.session_state['tweet_paper']['title'])
                st.session_state['search_tweet'] = tweet
                st.rerun()
            
            if 'search_tweet' in st.session_state:
                st.text_area("Your tweet:", st.session_state['search_tweet'], height=100)
    
    elif input_method == "Upload PDF":
        uploaded_file = st.file_uploader("Upload PDF", type="pdf")
        if uploaded_file and st.button("Process PDF"):
            text = extract_pdf_text(uploaded_file)
            st.session_state['upload_text'] = text
            st.success("PDF processed!")
        
        if 'upload_text' in st.session_state:
            if st.button("Generate Tweet from PDF"):
                tweet = generate_tweet(st.session_state['upload_text'], "Uploaded Paper")
                st.session_state['upload_tweet'] = tweet
                st.rerun()
            
            if 'upload_tweet' in st.session_state:
                st.text_area("Your tweet:", st.session_state['upload_tweet'], height=100)

# ============================================
# FOOTER
# ============================================

st.markdown("---")
st.markdown("⚠️ **Disclaimer:** AI-generated summaries may contain errors. Always verify critical information against original papers.")
st.markdown("- No data is stored permanently. Your privacy is respected.")
st.markdown("- Made for oncology researchers by researchers")
