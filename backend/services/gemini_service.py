"""
Gemini AI Analysis Service
Sends batched pod logs to Google Gemini for root cause analysis.
"""

import logging
import time
from typing import Any

from utils.logger import setup_logger
from models.schemas import AIAnalysis

logger = setup_logger("gemini_service", logging.INFO)

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
    logger.info("✅ Google Generative AI library available")
except ImportError:
    GEMINI_AVAILABLE = False
    logger.warning("⚠️ google-generativeai not installed - AI analysis will use mock responses")


ANALYSIS_PROMPT_TEMPLATE = """You are an expert Site Reliability Engineer (SRE) analyzing Kubernetes pod logs.

Analyze the following pod logs and provide a concise root cause analysis for each pod that has issues.

IMPORTANT: Only analyze pods that have actual error logs. For pods with no errors, skip them.
Respond in EXACTLY this format for each problematic pod:

Pod: <namespace>/<pod_name>
Root Cause: <one clear sentence explaining the root cause>
Impact: <one sentence describing the impact on the system>
Possible Fix: <one actionable fix recommendation>

---

Pod Logs:
{pod_logs}

Respond ONLY with the analysis in the format above. Do not include any other text, headers, or explanations.
If no pods have issues, respond with: "No issues detected across all pods."
"""


class GeminiService:
    """AI-powered log analysis using Google Gemini."""

    MAX_RETRIES = 2
    RETRY_DELAY = 3

    def __init__(self, config: dict[str, Any]):
        self.config = config
        gemini_config = config.get("gemini", {})
        self.model_name = gemini_config.get("model", "gemini-pro")
        self.max_tokens = gemini_config.get("max_tokens", 2048)
        self.temperature = gemini_config.get("temperature", 0.3)
        self.api_key = gemini_config.get("api_key")
        self.model = None
        
        if GEMINI_AVAILABLE and self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel(
                    self.model_name,
                    generation_config=genai.GenerationConfig(
                        max_output_tokens=self.max_tokens,
                        temperature=self.temperature,
                    )
                )
                logger.info(f"✅ Gemini AI initialized with model: {self.model_name}")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Gemini: {e}")
        else:
            if not self.api_key:
                logger.warning("⚠️ Gemini API key not configured - using mock analysis")

    def analyze_pods_batch(
        self,
        pod_logs: dict[str, list[str]],
    ) -> dict[str, AIAnalysis]:
        """
        Analyze logs for multiple pods in a single Gemini request.
        
        Args:
            pod_logs: Dict mapping "namespace/pod_name" -> list of error log lines
        
        Returns:
            Dict mapping "namespace/pod_name" -> AIAnalysis
        """
        if not pod_logs:
            logger.debug("No pod logs to analyze")
            return {}

        # Filter to only pods with actual error logs
        pods_with_errors = {k: v for k, v in pod_logs.items() if v}
        
        if not pods_with_errors:
            logger.info("No error logs found across all pods - skipping AI analysis")
            return {}

        logger.info(f"🤖 Sending {len(pods_with_errors)} pods with errors to Gemini for analysis")

        # Build batch prompt
        log_sections = []
        for pod_key, logs in pods_with_errors.items():
            log_text = "\n".join(logs[:20])  # Limit to 20 logs per pod
            log_sections.append(f"=== Pod: {pod_key} ===\n{log_text}")

        combined_logs = "\n\n".join(log_sections)
        prompt = ANALYSIS_PROMPT_TEMPLATE.format(pod_logs=combined_logs)

        # Get AI response
        raw_response = self._call_gemini(prompt)
        
        if not raw_response:
            logger.warning("Gemini returned empty response - using mock analysis")
            return self._mock_analysis(pods_with_errors)

        # Parse response into per-pod analyses
        return self._parse_analysis_response(raw_response, pods_with_errors)

    def _call_gemini(self, prompt: str) -> str:
        """Call Gemini API with retry logic."""
        if not self.model:
            return ""

        for attempt in range(self.MAX_RETRIES):
            try:
                response = self.model.generate_content(prompt)
                text = response.text.strip()
                logger.info(f"✅ Gemini analysis completed ({len(text)} chars)")
                return text

            except Exception as e:
                logger.error(f"Gemini API error (attempt {attempt + 1}): {e}")
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY * (attempt + 1))

        logger.error("All Gemini API attempts failed")
        return ""

    def _parse_analysis_response(
        self,
        raw_response: str,
        pods_with_errors: dict[str, list[str]],
    ) -> dict[str, AIAnalysis]:
        """Parse Gemini's structured response into AIAnalysis objects."""
        from datetime import datetime
        
        results = {}
        
        if "no issues detected" in raw_response.lower():
            return results

        # Split by pod sections
        # Each pod block starts with "Pod: namespace/pod_name"
        import re
        
        # Find all pod analysis blocks
        pod_blocks = re.split(r'\n(?=Pod:\s)', raw_response.strip())
        
        for block in pod_blocks:
            if not block.strip() or not block.startswith("Pod:"):
                continue
            
            try:
                lines = block.strip().split("\n")
                pod_key = None
                root_cause = "Unknown error detected"
                impact = "Service may be degraded"
                possible_fix = "Investigate logs and restart if necessary"

                for line in lines:
                    line = line.strip()
                    if line.startswith("Pod:"):
                        pod_key = line.replace("Pod:", "").strip()
                    elif line.startswith("Root Cause:"):
                        root_cause = line.replace("Root Cause:", "").strip()
                    elif line.startswith("Impact:"):
                        impact = line.replace("Impact:", "").strip()
                    elif line.startswith("Possible Fix:"):
                        possible_fix = line.replace("Possible Fix:", "").strip()

                if pod_key:
                    results[pod_key] = AIAnalysis(
                        root_cause=root_cause,
                        impact=impact,
                        possible_fix=possible_fix,
                        analyzed_at=datetime.utcnow(),
                        raw_response=block,
                    )
                    logger.debug(f"✅ Parsed analysis for {pod_key}")

            except Exception as e:
                logger.error(f"Error parsing Gemini response block: {e}\nBlock: {block[:200]}")

        logger.info(f"✅ Parsed {len(results)} pod analyses from Gemini response")
        return results

    def _mock_analysis(self, pods_with_errors: dict[str, list[str]]) -> dict[str, AIAnalysis]:
        """Generate mock AI analysis when Gemini is unavailable."""
        from datetime import datetime
        
        mock_analyses = {
            "order-service": AIAnalysis(
                root_cause="Database connection pool exhausted due to unclosed connections causing cascading failures",
                impact="Order processing completely halted, affecting ~2,000 transactions per hour",
                possible_fix="Restart pod to clear connection pool and investigate connection leak in DB client code",
                analyzed_at=datetime.utcnow(),
            ),
            "user-service": AIAnalysis(
                root_cause="Redis session cache experiencing high latency causing authentication timeouts at 89% memory saturation",
                impact="User login degraded, ~30% of authentication requests failing with 5xx errors",
                possible_fix="Scale Redis memory limit and implement connection timeout with exponential backoff retry",
                analyzed_at=datetime.utcnow(),
            ),
            "ml-inference": AIAnalysis(
                root_cause="GPU memory overflow during batch inference causing OOM kills and model reload loops",
                impact="ML inference latency increased 10x, batch jobs queuing indefinitely",
                possible_fix="Reduce batch size from 64 to 16, enable gradient checkpointing, or add GPU memory limits",
                analyzed_at=datetime.utcnow(),
            ),
            "worker": AIAnalysis(
                root_cause="Message queue connection dropping due to network partition between worker and RabbitMQ pods",
                impact="Background job processing halted, queue depth growing at 500 jobs/minute",
                possible_fix="Check network policies between namespaces and implement RabbitMQ heartbeat configuration",
                analyzed_at=datetime.utcnow(),
            ),
        }

        results = {}
        for pod_key in pods_with_errors:
            pod_name = pod_key.split("/")[-1] if "/" in pod_key else pod_key
            
            # Match to mock analysis
            for pattern, analysis in mock_analyses.items():
                if pattern in pod_name.lower():
                    results[pod_key] = analysis
                    break
            
            # Default analysis if no specific match
            if pod_key not in results:
                results[pod_key] = AIAnalysis(
                    root_cause="Multiple error conditions detected in pod logs suggesting resource or dependency issues",
                    impact="Service availability may be reduced with intermittent errors",
                    possible_fix="Review error logs, check resource limits, and consider restarting the pod",
                    analyzed_at=datetime.utcnow(),
                )

        return results
