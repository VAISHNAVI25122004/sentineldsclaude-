import hashlib
from typing import Optional
from pydantic import BaseModel
from backend.detector.entity_types import PIIEntityType

class TransformResult(BaseModel):
    original_value: str
    transformed_value: str
    method_used: str
    entity_type: PIIEntityType

class PIITransformer:
    def mask_email(self, email: str) -> str:
        parts = email.split('@')
        if len(parts) != 2:
            return self.redact(email)
        local, domain = parts
        masked_local = local[0] + "".join(['*' if c.isalnum() else c for c in local[1:]]) if len(local) > 0 else ""
        return f"{masked_local}@{domain}"

    def mask_phone(self, phone: str) -> str:
        import re
        if " " in phone:
            cc, rest = phone.split(" ", 1)
            rest_digits = re.sub(r'[\s\-]', '', rest)
            return f"{cc} " + "X" * (len(rest_digits) - 4) + rest_digits[-4:]
        else:
            return "X" * (len(phone) - 4) + phone[-4:] if len(phone) > 4 else "X"*len(phone)

    def mask_name(self, name: str) -> str:
        words = name.split()
        masked_words = [w[0] + "*" * (len(w) - 1) if len(w) > 0 else "" for w in words]
        return " ".join(masked_words)

    def tokenize(self, value: str, entity_type: str) -> str:
        h = hashlib.sha256(value.encode()).hexdigest()
        return f"TOKEN_{entity_type}_{h[:4]}"

    def redact(self, value: str) -> str:
        return "[REDACTED]"

    def mask_credit_card(self, value: str) -> str:
        res = []
        digits_seen = 0
        for char in reversed(value):
            if char.isdigit():
                if digits_seen < 4:
                    res.append(char)
                else:
                    res.append('*')
                digits_seen += 1
            else:
                res.append(char)
        return "".join(reversed(res))

    def mask_aadhaar(self, value: str) -> str:
        res = []
        digits_seen = 0
        for char in reversed(value):
            if char.isdigit():
                if digits_seen < 4:
                    res.append(char)
                else:
                    res.append('X')
                digits_seen += 1
            else:
                res.append(char)
        return "".join(reversed(res))

    def apply(self, value: str, entity_type: PIIEntityType, method: str = "auto") -> TransformResult:
        if method == "auto":
            if entity_type == PIIEntityType.EMAIL:
                transformed = self.mask_email(value)
                actual_method = "mask_email"
            elif entity_type == PIIEntityType.PHONE:
                transformed = self.mask_phone(value)
                actual_method = "mask_phone"
            elif entity_type == PIIEntityType.NAME:
                transformed = self.mask_name(value)
                actual_method = "mask_name"
            elif entity_type == PIIEntityType.CREDIT_CARD:
                transformed = self.mask_credit_card(value)
                actual_method = "mask_credit_card"
            elif entity_type == PIIEntityType.AADHAAR:
                transformed = self.mask_aadhaar(value)
                actual_method = "mask_aadhaar"
            elif entity_type == PIIEntityType.SSN:
                transformed = self.redact(value)
                actual_method = "redact"
            elif entity_type == PIIEntityType.PAN_CARD:
                transformed = self.tokenize(value, "PAN_CARD")
                actual_method = "tokenize"
            else:
                transformed = self.redact(value)
                actual_method = "redact"
        else:
            transformed = self.redact(value)
            actual_method = "redact"
            
        return TransformResult(
            original_value=value,
            transformed_value=transformed,
            method_used=actual_method,
            entity_type=entity_type
        )
