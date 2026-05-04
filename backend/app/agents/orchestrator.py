from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, END
from .pii_auditor import PIIAuditor
from ..services.policy_engine import PolicyEngine

class AgentState(TypedDict):
    query: str
    entities: List[Dict[str, Any]]
    risk: Dict[str, Any]
    sanitized_query: str
    final_response: str
    config: Dict[str, Any]

class SentinelOrchestrator:
    def __init__(self):
        self.auditor = PIIAuditor()
        self.policy_engine = PolicyEngine()
        self.workflow = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(AgentState)

        # Nodes
        workflow.add_node("audit", self._audit_step)
        workflow.add_node("policy", self._policy_step)
        workflow.add_node("llm_call", self._llm_step)

        # Edges
        workflow.set_entry_point("audit")
        workflow.add_edge("audit", "policy")
        workflow.add_edge("policy", "llm_call")
        workflow.add_edge("llm_call", END)

        return workflow.compile()

    async def _audit_step(self, state: AgentState) -> Dict:
        entities = await self.auditor.detect(state["query"])
        risk = self.auditor.calculate_risk_score(entities)
        return {"entities": entities, "risk": risk}

    def _policy_step(self, state: AgentState) -> Dict:
        profile = state.get("config", {}).get("policy_profile", "standard")
        sanitized = self.policy_engine.apply(state["query"], state["entities"], profile)
        return {"sanitized_query": sanitized}

    async def _llm_step(self, state: AgentState) -> Dict:
        # Here we would call an actual LLM (OpenAI, Anthropic, etc.)
        # For now, we simulate the sanitized response
        response = f"Simulated analysis of: {state['sanitized_query']}"
        return {"final_response": response}

    async def run(self, query: str, config: Dict[str, Any] = None):
        initial_state = {
            "query": query,
            "entities": [],
            "risk": {},
            "sanitized_query": "",
            "final_response": "",
            "config": config or {}
        }
        return await self.workflow.ainvoke(initial_state)
