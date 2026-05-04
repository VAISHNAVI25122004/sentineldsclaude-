import spacy
from typing import List, Dict, Any
import re

class PIIAuditor:
    def __init__(self):
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except:
            # Fallback if model not downloaded
            import os
            os.system("python -m spacy download en_core_web_sm")
            self.nlp = spacy.load("en_core_web_sm")
        
        # Additional regex for common PII
        self.regex_patterns = {
            "EMAIL": r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+',
            "PHONE": r'\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b',
            "SSN": r'\b\d{3}-\d{2}-\d{4}\b',
            "CREDIT_CARD": r'\b(?:\d[ -]*?){13,16}\b'
        }

    def _process_doc(self, doc, text: str) -> List[Dict[str, Any]]:
        entities = []
        for ent in doc.ents:
            if ent.label_ in ["PERSON", "ORG", "GPE", "DATE", "CARDINAL", "MONEY", "FAC", "LOC"]:
                entities.append({
                    "text": ent.text,
                    "label": ent.label_,
                    "start": ent.start_char,
                    "end": ent.end_char,
                    "method": "spacy"
                })
        
        for label, pattern in self.regex_patterns.items():
            for match in re.finditer(pattern, text):
                entities = [e for e in entities if not (
                    (e["start"] >= match.start() and e["start"] < match.end()) or 
                    (match.start() >= e["start"] and match.start() < e["end"])
                )]
                entities.append({
                    "text": match.group(),
                    "label": label,
                    "start": match.start(),
                    "end": match.end(),
                    "method": "regex"
                })
        return entities

    async def detect(self, text: str) -> List[Dict[str, Any]]:
        doc = self.nlp(text)
        return self._process_doc(doc, text)

    async def detect_batch(self, texts: List[str]) -> List[List[Dict[str, Any]]]:
        # Using nlp.pipe is an incredibly efficient optimization for large bulk data!
        results = []
        for doc, text in zip(self.nlp.pipe(texts, batch_size=50), texts):
            results.append(self._process_doc(doc, text))
        return results

    def calculate_risk_score(self, entities: List[Dict[str, Any]]) -> Dict[str, Any]:
        sensitivity_weights = {
            "PERSON": 0.5,
            "EMAIL": 0.7,
            "PHONE": 0.6,
            "SSN": 1.0,
            "CREDIT_CARD": 1.0,
            "ORG": 0.3,
            "MONEY": 0.4
        }
        if not entities:
            return {"score": 0.0, "category": "LOW"}
            
        max_score = 0.0
        for ent in entities:
            weight = sensitivity_weights.get(ent["label"], 0.2)
            if weight > max_score:
                max_score = weight
                
        # Add 0.05 for each additional entity, capped at 1.0
        risk_score = min(1.0, max_score + (0.05 * (len(entities) - 1)))
        
        category = "LOW"
        if risk_score > 0.7:
            category = "HIGH"
        elif risk_score > 0.3:
            category = "MEDIUM"
            
        return {"score": risk_score, "category": category}
