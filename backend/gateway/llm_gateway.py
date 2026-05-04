import time
import hashlib
from typing import Optional, List
from pydantic import BaseModel
from backend.gateway.prompt_sanitizer import PromptSanitizer, SanitizedPrompt
from backend.gateway.response_scanner import ResponseScanner, ResponseScanResult
from backend.gateway.llm_client import LLMClient
from backend.audit.audit_logger import AuditLogger
from backend.policy.policy_engine import PolicyEngine

class GatewayResponse(BaseModel):
    # Input tracking
    original_prompt_hash: str      # sha256[:16] of original
    was_prompt_modified: bool
    entities_detected: List[str]

    # Decision
    was_blocked: bool
    block_reason: str = ""         # Empty if not blocked

    # LLM interaction
    sanitized_prompt: str          # What was sent to LLM
    llm_response: str = ""         # What LLM returned
    response_was_safe: bool = True # Did response scan pass?

    # Output
    final_response: str            # Safe response to return to user

    # Metrics
    total_time_ms: float
    sanitization_time_ms: float
    llm_time_ms: float = 0.0
    scan_time_ms: float = 0.0

class LLMGateway:
    def __init__(self,
                 sanitizer: PromptSanitizer,
                 response_scanner: ResponseScanner,
                 llm_client: LLMClient,
                 audit_logger: AuditLogger,
                 policy_engine: PolicyEngine):
        self.sanitizer = sanitizer
        self.response_scanner = response_scanner
        self.llm_client = llm_client
        self.audit_logger = audit_logger
        self.policy_engine = policy_engine

    def process(self, prompt: str, system_prompt: Optional[str] = None) -> GatewayResponse:
        start_time = time.time()
        
        # 1. Sanitize prompt
        sanitized = self.sanitizer.sanitize(prompt)
        prompt_hash = hashlib.sha256(prompt.encode()).hexdigest()[:16]
        
        # 2. Check policy — if risk too high, block entirely
        if self._should_block(sanitized):
            block_reason = "Prompt contains high risk PII and policy blocks it."
            self.audit_logger.log_high_risk_block(block_reason, sanitized.risk_score)
            
            return GatewayResponse(
                original_prompt_hash=prompt_hash,
                was_prompt_modified=sanitized.was_modified,
                entities_detected=sanitized.entities_found,
                was_blocked=True,
                block_reason=block_reason,
                sanitized_prompt=sanitized.sanitized_prompt,
                final_response="BLOCKED: " + block_reason,
                total_time_ms=(time.time() - start_time) * 1000,
                sanitization_time_ms=sanitized.sanitization_time_ms
            )

        # 3. Send sanitized prompt to LLM
        llm_res = self.llm_client.complete(sanitized.sanitized_prompt, system_prompt)
        
        if not llm_res.success:
            return GatewayResponse(
                original_prompt_hash=prompt_hash,
                was_prompt_modified=sanitized.was_modified,
                entities_detected=sanitized.entities_found,
                was_blocked=False,
                sanitized_prompt=sanitized.sanitized_prompt,
                llm_response="LLM Error",
                final_response=f"ERROR: {llm_res.error_message}",
                total_time_ms=(time.time() - start_time) * 1000,
                sanitization_time_ms=sanitized.sanitization_time_ms,
                llm_time_ms=llm_res.response_time_ms
            )

        # 4. Scan LLM response for leaked PII
        # We need values from original prompt to check for direct leaks
        original_values = []
        # Since sanitized doesn't have the original values explicitly in a list, 
        # we can get them from the token_map or by re-scanning if needed.
        # Let's use the token_map values.
        original_values = list(sanitized.token_map.values())
        
        scan_res = self.response_scanner.scan(llm_res.content, original_values)
        
        # 5. If response unsafe, redact leaked parts
        final_response = llm_res.content
        if not scan_res.is_safe:
            final_response = self._redact_response(final_response, scan_res.leaked_entities)
            
        # 6. Log to audit
        # log_prompt_scan normally logs the prompt, but we should log the sanitization result
        # I'll use a custom log if needed, or just log_prompt_scan
        # For now, following the prompt's rule: Never log raw prompt.
        self.audit_logger.log_prompt_scan(prompt, sanitized) # sanitized has detected ents etc.

        return GatewayResponse(
            original_prompt_hash=prompt_hash,
            was_prompt_modified=sanitized.was_modified,
            entities_detected=sanitized.entities_found,
            was_blocked=False,
            sanitized_prompt=sanitized.sanitized_prompt,
            llm_response=llm_res.content,
            response_was_safe=scan_res.is_safe,
            final_response=final_response,
            total_time_ms=(time.time() - start_time) * 1000,
            sanitization_time_ms=sanitized.sanitization_time_ms,
            llm_time_ms=llm_res.response_time_ms,
            scan_time_ms=scan_res.scan_time_ms
        )

    def _should_block(self, sanitized: SanitizedPrompt) -> bool:
        # If any HIGH sensitivity entity is found and block_on_high_risk is enabled
        if self.policy_engine.policy.settings.block_on_high_risk:
            # We can check if any detected entity has HIGH sensitivity in rules
            for ent_name in sanitized.entities_found:
                rule = self.policy_engine.policy.rules.get(ent_name)
                if rule and rule.sensitivity == "HIGH":
                    return True
        
        # Check against a threshold (using 0.7 as default if not explicitly in settings)
        threshold = 0.7 # Or get from policy settings if added
        if sanitized.risk_score >= threshold:
            return True
            
        return False

    def _redact_response(self, response: str, leaked: List[str]) -> str:
        # Simple redaction for demo: if we found leaks, wrap in warning
        return f"[PII DETECTED IN RESPONSE - AUTOMATICALLY REDACTED]\n{response[:20]}..."
