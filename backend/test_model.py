import asyncio
from app.agents.pii_auditor import PIIAuditor
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def run_tests():
    logger.info("Initializing PIIAuditor model...")
    auditor = PIIAuditor()
    logger.info("PIIAuditor initialized successfully.")

    test_cases = [
        {
            "id": "test_1_no_pii",
            "text": "The company reported a 20% increase in revenue this quarter.",
            "expected_entities_count_gt": 0,
        },
        {
            "id": "test_2_person_name",
            "text": "Please contact John Smith for further details.",
            "expected_entities_match": {"label": "PERSON", "text": "John Smith"}
        },
        {
            "id": "test_3_email_and_phone",
            "text": "My phone number is 123-456-7890 and email is john.doe@example.com.",
            "expected_entities_match": [
                {"label": "EMAIL", "text": "john.doe@example.com"},
                {"label": "PHONE", "text": "123-456-7890"}
            ]
        },
        {
            "id": "test_4_financial",
            "text": "The transaction of $500 was completed.",
            "expected_entities_match": {"label": "MONEY", "text": "500"}
        },
        {
            "id": "test_5_credit_card",
            "text": "Use the credit card 1234-5678-9012-3456 to pay.",
            "expected_entities_match": {"label": "CREDIT_CARD", "text": "1234-5678-9012-3456"}
        }
    ]

    for test in test_cases:
        logger.info(f"--- Running Test: {test['id']} ---")
        logger.info(f"Input text: '{test['text']}'")
        
        entities = await auditor.detect(test['text'])
        logger.info(f"Detected entities: {entities}")
        
        risk = auditor.calculate_risk_score(entities)
        logger.info(f"Calculated risk: {risk}")
        logger.info("-" * 40)

if __name__ == "__main__":
    asyncio.run(run_tests())
