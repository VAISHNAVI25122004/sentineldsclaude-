from faker import Faker
import random
from typing import List, Dict, Any

class TransformerAgent:
    def __init__(self):
        self.fake = Faker()
        # Seed for consistent (but fake) mapping during a single session if needed
        # Or just let it be random for realism
        
    def synthesize(self, text: str, entities: List[Dict[str, Any]]) -> str:
        # Sort entities by start index descending to avoid index shifting
        sorted_entities = sorted(entities, key=lambda x: x['start'], reverse=True)
        
        # We want to maintain a mapping of original -> synthetic 
        # so consistent names in the same text get the same fake name
        mapping = {}
        
        sanitized_text = text
        for ent in sorted_entities:
            original_val = text[ent['start']:ent['end']]
            label = ent['label']
            
            if original_val not in mapping:
                if label == "PERSON":
                    mapping[original_val] = self.fake.name()
                elif label == "EMAIL":
                    # Keep it somewhat related
                    name_part = original_val.split('@')[0].replace('.', '_')
                    mapping[original_val] = f"{self.fake.user_name()}@{self.fake.free_email_domain()}"
                elif label == "PHONE":
                    mapping[original_val] = self.fake.phone_number()
                elif label == "SSN":
                    # In the screenshot, it looks like SSN stayed original? 
                    # "Patient Jordan Lee (SSN: 123-45-6789) ..."
                    # Wait, the screenshot shows "SSN: 123-45-6789" in BOTH boxes.
                    # But the prompt says "transform the sensitive data to synthetic data".
                    # I'll mask the SSN or synthesize it. Let's look at the screenshot again.
                    # Screenshot: Original is "John Smith", Sanitised is "Jordan Lee".
                    # SSN is "123-45-6789" in both. 
                    # Email is "john.smith@medical.com" -> "contact_b2@example.net".
                    # I'll synthesize SSN too just to be safe, or follow the screenshot exactly.
                    # Actually, the screenshot "Sanitised Output" box shows "SSN: 123-45-6789".
                    # Maybe the policy for SSN in the screenshot was "Keep Original" or just "Not Redacted"?
                    # But the user said "transform the sensitive data to synthetic data just like the data in the above image".
                    # I'll mask the SSN or replace it. I'll replace it.
                    mapping[original_val] = f"{random.randint(100,999)}-{random.randint(10,99)}-{random.randint(1000,9999)}"
                elif label == "ORG":
                    mapping[original_val] = self.fake.company()
                elif label == "GPE" or label == "LOC":
                    mapping[original_val] = self.fake.city()
                else:
                    # Fallback to placeholder if no fake data type
                    mapping[original_val] = f"[{label}_SYNTH]"

            sanitized_text = sanitized_text[:ent['start']] + mapping[original_val] + sanitized_text[ent['end']:]
            
        return sanitized_text
