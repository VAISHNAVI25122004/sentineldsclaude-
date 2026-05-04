from enum import Enum

class PIIEntityType(str, Enum):
    EMAIL = "EMAIL"
    PHONE = "PHONE"
    NAME = "NAME"
    ADDRESS = "ADDRESS"
    DATE_OF_BIRTH = "DATE_OF_BIRTH"
    CREDIT_CARD = "CREDIT_CARD"
    SSN = "SSN"
    AADHAAR = "AADHAAR"
    PAN_CARD = "PAN_CARD"
    IP_ADDRESS = "IP_ADDRESS"
    BANK_ACCOUNT = "BANK_ACCOUNT"
    PASSPORT = "PASSPORT"
    UNKNOWN = "UNKNOWN"

    @property
    def sensitivity_level(self) -> str:
        if self in (
            PIIEntityType.SSN,
            PIIEntityType.CREDIT_CARD,
            PIIEntityType.BANK_ACCOUNT,
            PIIEntityType.AADHAAR,
            PIIEntityType.PAN_CARD,
            PIIEntityType.PASSPORT,
        ):
            return "HIGH"
        elif self in (
            PIIEntityType.EMAIL,
            PIIEntityType.PHONE,
            PIIEntityType.DATE_OF_BIRTH,
            PIIEntityType.IP_ADDRESS,
        ):
            return "MEDIUM"
        elif self in (
            PIIEntityType.NAME,
            PIIEntityType.ADDRESS,
        ):
            return "LOW"
        return "LOW"
