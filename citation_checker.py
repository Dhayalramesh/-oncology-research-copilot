"""Verify citations exist in PubMed"""
import requests
import re
from typing import List, Dict

class CitationChecker:
    def __init__(self):
        self.pubmed_base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    
    def extract_citations(self, text: str) -> List[str]:
        """Extract PMID or DOI references from text"""
        # Look for PMID: 12345678 pattern
        pmids = re.findall(r'PMID:\s*(\d+)', text, re.IGNORECASE)
        # Look for 7-8 digit numbers that might be PMIDs
        potential_pmids = re.findall(r'\b(\d{7,8})\b', text)
        
        # Also look for DOIs
        dois = re.findall(r'10\.\d{4,9}/[-._;()/:A-Z0-9]+', text, re.IGNORECASE)
        
        return list(set(pmids + potential_pmids))
    
    def verify_pmid(self, pmid: str) -> Dict:
        """Check if a PMID exists in PubMed"""
        url = f"{self.pubmed_base}esummary.fcgi"
        params = {
            "db": "pubmed",
            "id": pmid,
            "retmode": "json"
        }
        
        try:
            response = requests.get(url, params=params, timeout=5)
            data = response.json()
            
            if "result" in data and pmid in data["result"]:
                result = data["result"][pmid]
                return {
                    "exists": True,
                    "title": result.get("title", "Unknown"),
                    "pmid": pmid
                }
        except:
            pass
        
        return {"exists": False, "pmid": pmid}
    
    def verify_all_citations(self, text: str) -> List[Dict]:
        """Verify all citations in text"""
        citations = self.extract_citations(text)
        results = []
        
        for citation in citations[:10]:  # Limit to 10 to avoid rate limits
            if citation.isdigit() and len(citation) >= 7:
                results.append(self.verify_pmid(citation))
        
        return results