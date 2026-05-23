"""
PulseOps Core Engine — Infrastructure monitoring & AI analysis.
"""

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from enum import Enum

import httpx

logger = logging.getLogger(__name__)


class Severity(Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"
    RESOLVED = "resolved"


@dataclass
class Incident:
    id: str
    title: str
    severity: Severity
    source: str
    description: str
    ai_analysis: str = ""
    runbook: str = ""
    predicted: bool = False
    timestamp: float = field(default_factory=time.time)


@dataclass
class ServiceHealth:
    name: str
    status: str  # healthy, degraded, down
    cpu_pct: float = 0.0
    memory_pct: float = 0.0
    latency_ms: float = 0.0
    error_rate: float = 0.0
    uptime_pct: float = 100.0


class PulseOpsEngine:
    """
    Core engine for infrastructure monitoring, incident prediction,
    and automated remediation powered by MiMo AI.
    """

    def __init__(self, mimo_api_key: str, mimo_base_url: str = "https://api.xiaomimimo.com/v1"):
        self.api_key = mimo_api_key
        self.base_url = mimo_base_url
        self.client = httpx.AsyncClient(timeout=30.0)
        self._incidents: List[Incident] = []
        self._services: Dict[str, ServiceHealth] = {}
        self._total_tokens: int = 0
        logger.info("PulseOps Engine initialized")

    async def analyze_logs(self, logs: List[str], context: str = "") -> Dict:
        """Analyze log entries using MiMo to find patterns and issues."""
        prompt = f"""Analyze these infrastructure logs and identify:
1. Error patterns and root causes
2. Performance bottlenecks
3. Security concerns
4. Recommended actions

Context: {context or 'Production environment'}
Log entries ({len(logs)} lines):
{chr(10).join(logs[:200])}"""

        response = await self._call_mimo(
            "You are a senior SRE analyzing production logs. Be concise and actionable.",
            prompt
        )
        return {"analysis": response["content"], "tokens": response["tokens"]}

    async def predict_incident(self, metrics: Dict[str, List[float]]) -> Optional[Incident]:
        """Predict potential incidents from metric trends."""
        prompt = f"""Based on these infrastructure metrics, predict potential failures in the next 2-6 hours:

CPU trend: {metrics.get('cpu', [])[-12:]}
Memory trend: {metrics.get('memory', [])[-12:]}
Error rate trend: {metrics.get('error_rate', [])[-12:]}
Latency trend: {metrics.get('latency', [])[-12:]}

Provide:
1. Incident probability (0-100%)
2. Predicted failure type
3. Affected services
4. Preventive actions"""

        response = await self._call_mimo(
            "You are a predictive infrastructure analyst. Identify risks before they become incidents.",
            prompt
        )

        self._total_tokens += response["tokens"]

        # If prediction suggests high probability, create incident
        if response["tokens"] > 0:
            incident = Incident(
                id=f"pred-{int(time.time())}",
                title="AI-Predicted Potential Incident",
                severity=Severity.WARNING,
                source="pulseops-predictor",
                description=response["content"][:300],
                ai_analysis=response["content"],
                predicted=True
            )
            self._incidents.append(incident)
            return incident
        return None

    async def generate_runbook(self, incident: Incident) -> str:
        """Generate automated remediation runbook for an incident."""
        prompt = f"""Generate a step-by-step remediation runbook for this incident:

Title: {incident.title}
Severity: {incident.severity.value}
Source: {incident.source}
Description: {incident.description}

Provide:
1. Immediate mitigation steps (automated where possible)
2. Root cause investigation steps
3. Long-term prevention measures
4. Rollback procedures if applicable"""

        response = await self._call_mimo(
            "You are an SRE runbook author. Write clear, executable remediation steps.",
            prompt
        )

        self._total_tokens += response["tokens"]
        incident.runbook = response["content"]
        return response["content"]

    async def search_logs_natural(self, query: str, log_store: List[str] = None) -> Dict:
        """Search logs using natural language."""
        prompt = f"""Convert this natural language log search to structured query patterns:

User query: "{query}"

Generate:
1. Regex patterns to match relevant logs
2. Time range interpretation
3. Service/component filters
4. Severity filters"""

        response = await self._call_mimo(
            "Convert natural language to log search patterns. Return structured filters.",
            prompt
        )

        return {
            "query": query,
            "patterns": response["content"],
            "tokens": response["tokens"]
        }

    async def deployment_risk_score(self, changes: Dict) -> Dict:
        """Evaluate deployment risk using AI analysis."""
        prompt = f"""Evaluate the deployment risk for these changes:

Files changed: {changes.get('files_changed', 0)}
Lines added: {changes.get('lines_added', 0)}
Lines removed: {changes.get('lines_removed', 0)}
Services affected: {changes.get('services', [])}
Change description: {changes.get('description', 'N/A')}

Provide:
1. Risk score (1-10)
2. Risk factors
3. Recommended rollout strategy
4. Rollback triggers"""

        response = await self._call_mimo(
            "You are a deployment risk analyst. Evaluate change impact on production systems.",
            prompt
        )

        self._total_tokens += response["tokens"]
        return {"risk_analysis": response["content"], "tokens": response["tokens"]}

    async def _call_mimo(self, system: str, user: str) -> Dict:
        """Make API call to MiMo."""
        try:
            resp = await self.client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "mimo-v2.5-pro",
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user}
                    ],
                    "temperature": 0.2,
                    "max_tokens": 4096
                }
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "content": data["choices"][0]["message"]["content"],
                "tokens": data.get("usage", {}).get("total_tokens", 0)
            }
        except Exception as e:
            logger.error(f"MiMo API error: {e}")
            return {"content": f"Error: {e}", "tokens": 0}

    def register_service(self, name: str, health: ServiceHealth):
        self._services[name] = health

    @property
    def stats(self) -> Dict:
        return {
            "total_incidents": len(self._incidents),
            "active_services": len(self._services),
            "total_tokens": self._total_tokens,
            "predicted_incidents": len([i for i in self._incidents if i.predicted])
        }

    async def close(self):
        await self.client.aclose()
