"""
Groq LLM Client for generating user-friendly explanations.
"""
import os
import json 
from typing import List, Optional
from groq import AsyncGroq  # <-- MODIFIED: Import AsyncGroq
from dotenv import load_dotenv
import logging

# Use schemas for Pydantic models
from .schemas import Issue, CompatibilityReport

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# --- System prompt for batch JSON mode ---
SYSTEM_PROMPT = """
You are a helpful PC building expert. Your task is to explain technical compatibility issues to a beginner.
The user will provide a JSON list of issues.
You MUST respond with ONLY a valid JSON list of strings.
Each string in the list should be a simple, 2-3 sentence explanation for the corresponding issue in the input list.
Do not add any other text, greetings, or markdown. Your entire response must be a single JSON list.
Example input: [{"index": 0, "message": "CPU socket mismatch"}, {"index": 1, "message": "RAM speed too high"}]
Example output: ["This means the CPU won't physically fit in the motherboard.", "This RAM is faster than the motherboard supports, so it will be slowed down."]
"""


class GroqExplainer:
    """Client for generating user-friendly explanations using Groq LLM."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        
        if not self.api_key:
            raise ValueError("GROQ_API_KEY not found.")
        
        # --- MODIFIED: Use AsyncGroq ---
        self.client = AsyncGroq(api_key=self.api_key)
        # --- END MODIFIED ---
        
        self.model = "llama-3.1-70b-versatile" # Updated model
        logger.info(f"Groq client initialized with model: {self.model}")
    

    # --- MODIFIED: Make the function asynchronous ---
    async def enhance_full_report(self, report: CompatibilityReport) -> CompatibilityReport:
    # --- END MODIFIED ---
        """
        Enhance entire compatibility report with LLM explanations
        using a single batch API call.
        """
        logger.info(f"Enhancing compatibility report: {report.build_id}")
        
        # Find issues that need explaining (ERROR or WARNING)
        issues_to_explain = [
            issue for issue in report.issues if issue.level in ["ERROR", "WARNING"]
        ]
        
        # Set explanations for INFO issues (no LLM needed)
        for issue in report.issues:
            if issue.level == "INFO":
                issue.llm_explanation = issue.explanation

        if not issues_to_explain:
            logger.info("No issues found that require LLM explanation.")
            return report

        try:
            # Build the single batch prompt
            prompt = self._build_batch_prompt(issues_to_explain)
            
            # --- MODIFIED: 'await' the async call ---
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7, max_tokens=1500, top_p=0.9
            )
            # --- END MODIFIED ---
            
            llm_response_content = response.choices[0].message.content.strip()
            
            # --- NEW: Robust JSON Parsing ---
            try:
                # Parse the JSON list of explanations
                explanations = json.loads(llm_response_content)
            except json.JSONDecodeError:
                logger.error(f"LLM returned invalid JSON. Content: {llm_response_content}")
                # Raise a generic error to be caught by the outer block
                raise ValueError("LLM did not return valid JSON.")
            # --- END NEW ---
            
            if not isinstance(explanations, list) or len(explanations) != len(issues_to_explain):
                raise ValueError(
                    f"LLM returned malformed data. "
                    f"Expected list of {len(issues_to_explain)}, got: {explanations}"
                )

            # Map explanations back to the original issues
            for issue, explanation in zip(issues_to_explain, explanations):
                issue.llm_explanation = explanation
        
        except Exception as e:
            logger.error(f"Error enhancing report with batch LLM: {e}. Falling back to default explanations.")
            # Fallback: just use the technical explanation
            for issue in issues_to_explain:
                issue.llm_explanation = issue.explanation # Fallback
        
        logger.info("Report enhancement complete")
        return report

    def _build_batch_prompt(self, issues: List[Issue]) -> str:
        """Builds a single JSON string prompt for a list of issues."""
        issue_list_for_prompt = []
        for i, issue in enumerate(issues):
            issue_list_for_prompt.append({
                "index": i,
                "level": issue.level,
                "category": issue.category,
                "message": issue.message,
                "technical_details": issue.explanation
            })
        # We send a JSON string as the prompt content
        return json.dumps(issue_list_for_prompt, indent=2)


class MockGroqExplainer(GroqExplainer):
    """Mock version for testing without actual API calls."""
    
    def __init__(self):
        self.api_key = "mock_key"
        self.client = None
        self.model = "mock_model"
        logger.info("Mock Groq client initialized (no API calls)")
    
    # --- MODIFIED: Make this async to match the parent class interface ---
    async def enhance_full_report(self, report: CompatibilityReport) -> CompatibilityReport:
    # --- END MODIFIED ---
        """
        Mock enhancement, completely overrides the parent method
        to avoid making any API calls.
        """
        logger.info(f"Mock-enhancing report: {report.build_id}")
        for issue in report.issues:
            if issue.level in ["ERROR", "WARNING"]:
                issue.llm_explanation = f"This is a mock explanation for {issue.category}. {issue.explanation}"
            else:
                # Also set INFO explanations
                issue.llm_explanation = issue.explanation
        return report