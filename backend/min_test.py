import asyncio
import traceback
from app.agents.pii_auditor import PIIAuditor

async def run_tests():
    with open("test_output_clean.txt", "w", encoding="utf-8") as f:
        try:
            auditor = PIIAuditor()
            f.write("PIIAuditor initialized successfully.\n")

            test_cases = [
                {
                    "id": "test_1_no_pii",
                    "text": "The company reported a 20% increase in revenue this quarter."
                },
                {
                    "id": "test_2_person_name",
                    "text": "Please contact John Smith for further details."
                },
                {
                    "id": "test_3_email_and_phone",
                    "text": "My phone number is 123-456-7890 and email is john.doe@example.com."
                },
                {
                    "id": "test_4_financial",
                    "text": "The transaction of $500 was completed."
                },
                {
                    "id": "test_5_credit_card",
                    "text": "Use the credit card 1234-5678-9012-3456 to pay."
                }
            ]

            for test in test_cases:
                f.write(f"--- Running Test: {test['id']} ---\n")
                f.write(f"Input text: '{test['text']}'\n")
                
                entities = await auditor.detect(test['text'])
                f.write(f"Detected entities: {entities}\n")
                
                risk = auditor.calculate_risk_score(entities)
                f.write(f"Calculated risk: {risk}\n")
                f.write("-" * 40 + "\n")
                
        except Exception as e:
            f.write(f"Error during tests: {str(e)}\n")
            f.write(traceback.format_exc())

if __name__ == "__main__":
    asyncio.run(run_tests())
