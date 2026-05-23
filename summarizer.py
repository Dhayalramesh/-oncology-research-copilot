"""Handle LLM summarization"""
from groq import Groq
import os
from dotenv import load_dotenv
from typing import List, Dict

load_dotenv()

class Summarizer:
    def __init__(self):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        self.model = "llama3-70b-8192"  # Free tier
        
    def summarize_abstract(self, paper: Dict) -> str:
        """Generate a structured summary from a paper's abstract"""
        
        prompt = f"""You are an oncology research assistant. Summarize this paper for a busy cancer researcher.

Title: {paper['title']}
Journal: {paper['journal']} ({paper['year']})

Abstract: {paper['abstract']}

Provide a summary with EXACTLY these 5 sections (use these headers):

1. WHAT THEY FOUND: (1 sentence, plain English)
2. WHY IT MATTERS: (1 sentence for cancer research)
3. KEY NUMBERS: (any p-values, hazard ratios, IC50s, or counts mentioned)
4. LIMITATION: (1 sentence, be honest)
5. BOTTOM LINE: (1 sentence for a clinician)

Keep each section to 1-2 sentences. Be specific. No fluff."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=500
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error summarizing: {str(e)}\n\nAbstract preview: {paper['abstract'][:500]}..."
    
    def summarize_pdf(self, text: str, filename: str) -> str:
        """Summarize uploaded PDF content"""
        
        prompt = f"""You are an oncology research assistant. Summarize this research paper.

Filename: {filename}

Content (first 10,000 characters):
{text[:8000]}

Provide a summary with:

1. STUDY GOAL: What were they trying to find out?
2. METHODS: How did they do it? (1-2 sentences)
3. KEY FINDINGS: What did they discover? (2-3 bullet points)
4. CLINICAL RELEVANCE: How does this help cancer patients?
5. CONFIDENCE: Low/Medium/High and why (1 sentence)

Be concise. Use bullet points for findings."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=800
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error: {str(e)}"
    
    def compare_papers(self, paper1: Dict, paper2: Dict) -> str:
        """Compare two papers side by side"""
        
        prompt = f"""Compare these two cancer research papers:

PAPER A:
Title: {paper1['title']}
Journal: {paper1['journal']} ({paper1['year']})
Abstract: {paper1['abstract']}

PAPER B:
Title: {paper2['title']}
Journal: {paper2['journal']} ({paper2['year']})
Abstract: {paper2['abstract']}

Answer:
1. Do they agree or contradict? (1 sentence)
2. What does Paper A add that Paper B doesn't?
3. What does Paper B add that Paper A doesn't?
4. If a clinician had to choose which to trust more, which and why?
5. What experiment would resolve any differences?

Keep responses short. Be specific."""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
            max_tokens=600
        )
        return response.choices[0].message.content
    
    def generate_tweet_thread(self, paper: Dict, summary: str) -> str:
        """Turn a paper summary into a Twitter thread"""
        
        prompt = f"""Turn this paper summary into a Twitter thread (5 tweets max). Use emojis and make it engaging.

Paper: {paper['title']}
Journal: {paper['journal']}

Summary:
{summary}

Create thread where:
Tweet 1: Hook + paper title + 🧵
Tweet 2: Main finding
Tweet 3: Why it matters
Tweet 4: Key number or limitation
Tweet 5: Link to paper + @mention your lab if relevant

Make each tweet under 280 chars. Use line breaks between tweets."""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.6,
            max_tokens=800
        )
        return response.choices[0].message.content