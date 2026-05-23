"""
Oncology Research Copilot - REST API
For programmatic access and integrations
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict
import os
from dotenv import load_dotenv
from groq import Groq
import requests
import xml.etree.ElementTree as ET
import tempfile
import PyPDF2
import re
from contextlib import asynccontextmanager

load_dotenv()

# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("🚀 Starting Oncology Research Copilot API...")
    yield
    # Shutdown
    print("👋 Shutting down...")

# Create FastAPI app
app = FastAPI(
    title="Oncology Research Copilot API",
    description="AI-powered literature summarization for cancer researchers",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Groq
api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    print("⚠️ Warning: GROQ_API_KEY not found in environment")
    groq_client = None
else:
    groq_client = Groq(api_key=api_key)

# Models
class SearchRequest(BaseModel):
    query: str
    max_results: int = 5

class Paper(BaseModel):
    pmid: str
    title: str
    abstract: str
    authors: List[str]
    journal: str
    year: str
    url: str

class SummarizeRequest(BaseModel):
    title: str
    abstract: str
    journal: Optional[str] = None
    year: Optional[str] = None

class CompareRequest(BaseModel):
    paper1: Dict
    paper2: Dict

# PubMed Search Functions
class PubMedAPI:
    @staticmethod
    def search(query: str, max_results: int = 5) -> List[Dict]:
        """Search PubMed and return papers"""
        base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
        
        # Search for IDs
        search_url = f"{base_url}esearch.fcgi"
        params = {
            "db": "pubmed",
            "term": query,
            "retmax": max_results,
            "retmode": "json"
        }
        
        try:
            response = requests.get(search_url, params=params, timeout=30)
            data = response.json()
            pmids = data.get("esearchresult", {}).get("idlist", [])
            
            if not pmids:
                return []
            
            # Fetch details
            fetch_url = f"{base_url}efetch.fcgi"
            fetch_params = {
                "db": "pubmed",
                "id": ",".join(pmids),
                "retmode": "xml"
            }
            
            xml_response = requests.get(fetch_url, params=fetch_params, timeout=30)
            return PubMedAPI._parse_pubmed_xml(xml_response.text)
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"PubMed search failed: {str(e)}")
    
    @staticmethod
    def _parse_pubmed_xml(xml_text: str) -> List[Dict]:
        """Parse PubMed XML response"""
        papers = []
        root = ET.fromstring(xml_text)
        
        for article in root.findall(".//PubmedArticle"):
            try:
                title_elem = article.find(".//ArticleTitle")
                title = title_elem.text if title_elem is not None else "No title"
                
                abstract_elem = article.find(".//AbstractText")
                abstract = abstract_elem.text if abstract_elem is not None else "No abstract"
                
                pmid_elem = article.find(".//PMID")
                pmid = pmid_elem.text if pmid_elem is not None else ""
                
                authors = []
                for author in article.findall(".//Author"):
                    last = author.find("LastName")
                    first = author.find("ForeName")
                    if last is not None:
                        author_name = f"{first.text if first is not None else ''} {last.text}".strip()
                        if author_name:
                            authors.append(author_name)
                
                journal_elem = article.find(".//Journal/Title")
                journal = journal_elem.text if journal_elem is not None else "Unknown"
                
                year_elem = article.find(".//PubDate/Year")
                year = year_elem.text if year_elem is not None else "N/A"
                
                papers.append({
                    "pmid": pmid,
                    "title": title,
                    "abstract": abstract,
                    "authors": authors[:5],
                    "journal": journal,
                    "year": year,
                    "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
                })
            except Exception:
                continue
        
        return papers

# API Endpoints
@app.get("/")
async def root():
    return {
        "service": "Oncology Research Copilot API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": [
            "/search",
            "/summarize",
            "/compare",
            "/health"
        ]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "groq_available": groq_client is not None,
        "timestamp": __import__("datetime").datetime.now().isoformat()
    }

@app.post("/search", response_model=List[Paper])
async def search_papers(request: SearchRequest):
    """Search PubMed for papers"""
    if not request.query:
        raise HTTPException(status_code=400, detail="Query is required")
    
    papers = PubMedAPI.search(request.query, request.max_results)
    return papers

@app.post("/summarize")
async def summarize_paper(request: SummarizeRequest):
    """Generate AI summary of a paper"""
    if not groq_client:
        raise HTTPException(status_code=503, detail="Groq API not configured")
    
    if not request.abstract:
        raise HTTPException(status_code=400, detail="Abstract is required")
    
    prompt = f"""Summarize this cancer research paper:

Title: {request.title}
Journal: {request.journal or 'Unknown'} ({request.year or 'N/A'})

Abstract: {request.abstract[:3000]}

Provide:
1. Main finding (1 sentence)
2. Why it matters (1 sentence)
3. Key numbers (if any)
4. Bottom line (1 sentence)"""
    
    try:
        response = groq_client.chat.completions.create(
            model="llama3-70b-8192",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=500
        )
        
        return {
            "pmid": getattr(request, 'pmid', None),
            "title": request.title,
            "summary": response.choices[0].message.content,
            "model": "llama3-70b-8192"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Summarization failed: {str(e)}")

@app.post("/compare")
async def compare_papers(request: CompareRequest):
    """Compare two papers"""
    if not groq_client:
        raise HTTPException(status_code=503, detail="Groq API not configured")
    
    prompt = f"""Compare these cancer research papers:

PAPER A:
Title: {request.paper1.get('title', 'Unknown')}
Abstract: {request.paper1.get('abstract', '')[:1500]}

PAPER B:
Title: {request.paper2.get('title', 'Unknown')}
Abstract: {request.paper2.get('abstract', '')[:1500]}

Answer:
1. Do they agree or contradict?
2. What does Paper A add uniquely?
3. What does Paper B add uniquely?
4. Which is more trustworthy and why?
5. What experiment would resolve differences?"""
    
    try:
        response = groq_client.chat.completions.create(
            model="llama3-70b-8192",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
            max_tokens=600
        )
        
        return {
            "paper1_title": request.paper1.get('title'),
            "paper2_title": request.paper2.get('title'),
            "comparison": response.choices[0].message.content
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Comparison failed: {str(e)}")

@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):
    """Upload and summarize a PDF"""
    if not groq_client:
        raise HTTPException(status_code=503, detail="Groq API not configured")
    
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        # Extract text
        text = ""
        with open(tmp_path, 'rb') as f:
            pdf_reader = PyPDF2.PdfReader(f)
            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        
        # Clean up
        os.unlink(tmp_path)
        
        if len(text) < 100:
            raise HTTPException(status_code=400, detail="Could not extract enough text from PDF")
        
        # Summarize
        prompt = f"""Summarize this research paper:

Filename: {file.filename}

Content: {text[:8000]}

Provide structured summary with:
- Study Goal
- Methods
- Key Findings (bullet points)
- Clinical Relevance
- Confidence Level (Low/Medium/High) and why"""
        
        response = groq_client.chat.completions.create(
            model="llama3-70b-8192",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=700
        )
        
        return {
            "filename": file.filename,
            "summary": response.choices[0].message.content,
            "characters_extracted": len(text)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF processing failed: {str(e)}")

# Run with: uvicorn api:app --reload --port 8000
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)