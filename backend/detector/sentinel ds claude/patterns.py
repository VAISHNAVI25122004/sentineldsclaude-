import re
from .entity_types import PIIEntityType

# Compiled regex patterns for PII detection
REGEX_PATTERNS = {
    # Standard email format
    PIIEntityType.EMAIL: re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', re.IGNORECASE),
    
    # Phone numbers: Indian formats (10-digit, +91 prefix) and international
    PIIEntityType.PHONE: re.compile(r'(?<!\d)(?:\+?91[\-\s]?)?[6789]\d{9}(?!\d)|(?<!\d)(?:\+\d{1,3}[\-\s]?)?\(?\d{3}\)?[\-\s]?\d{3}[\-\s]?\d{4}(?!\d)'),
    
    # Credit Card: Visa, Mastercard, Amex (with optional spaces/dashes)
    PIIEntityType.CREDIT_CARD: re.compile(r'(?<![\d\-])(?:4[0-9]{12}(?:[0-9]{3})?|(?:5[1-5][0-9]{2}|222[1-9]|22[3-9][0-9]|2[3-6][0-9]{2}|27[01][0-9]|2720)[0-9]{12}|3[47][0-9]{13})(?![\d\-])|(?<![\d\-])(?:\d{4}[\s\-]){3}\d{4}(?![\d\-])'),
    
    # SSN: XXX-XX-XXXX format
    PIIEntityType.SSN: re.compile(r'(?<!\d)(?!000|666|9\d{2})\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?!\d)'),
    
    # Aadhaar: 12-digit number with optional spaces every 4 digits
    PIIEntityType.AADHAAR: re.compile(r'(?<![\d\-])\d{4}[\s\-]?\d{4}[\s\-]?\d{4}(?![\d\-])'),
    
    # PAN Card: ABCDE1234F (5 alpha + 4 digit + 1 alpha)
    PIIEntityType.PAN_CARD: re.compile(r'\b[A-Za-z]{5}\d{4}[A-Za-z]{1}\b'),
    
    # IP Address: IPv4 format
    PIIEntityType.IP_ADDRESS: re.compile(r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b'),
    
    # Date of Birth: DD/MM/YYYY, MM-DD-YYYY, YYYY-MM-DD
    PIIEntityType.DATE_OF_BIRTH: re.compile(r'\b(?:\d{2}[/-]\d{2}[/-]\d{4}|\d{4}[/-]\d{2}[/-]\d{2})\b')
}
