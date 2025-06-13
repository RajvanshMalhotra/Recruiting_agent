# Agent brain - decision making logic
import json
from typing import Dict, Any


class RecruiterBrain:
    """AI-powered decision making for the recruiting agent"""
    
    def __init__(self, model):
        self.model = model
    
    def decide(self, state) -> Dict[str, str]:
        """
        Decide the next action based on current state
        
        Returns:
            Dict with 'action' and 'reasoning' keys
        """
        context = state.get_context()
        
        # Build decision prompt
        prompt = self._build_decision_prompt(state, context)
        
        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Clean markdown if present
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0]
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0]
            
            decision = json.loads(response_text.strip())
            
            # Validate decision
            if "action" not in decision:
                decision["action"] = "stop"
                decision["reasoning"] = "Invalid decision format, stopping"
            
            print(f"Brain decision: {decision['action']} - {decision.get('reasoning', '')}")
            return decision
            
        except Exception as e:
            print(f"Error in brain decision: {e}")
            return {
                "action": "stop",
                "reasoning": f"Error in decision making: {str(e)}"
            }
    
    def _build_decision_prompt(self, state, context: Dict[str, Any]) -> str:
        """Build the decision prompt for the AI"""
        
        prompt = """You are a recruiting agent. Based on the current state, decide the next action.

Current State:
"""
        
        # Add context information
        if context["has_error"]:
            prompt += f"- ERROR: {state.error}\n"
        
        prompt += f"- Job parsed: {context['job_parsed']}\n"
        prompt += f"- Search attempted: {context['search_attempted']}\n"
        prompt += f"- Search succeeded: {context['search_succeeded']}\n"
        prompt += f"- Number of candidates found: {context['num_candidates']}\n"
        prompt += f"- Actions taken so far: {', '.join(context['actions_taken']) if context['actions_taken'] else 'None'}\n"
        
        # Add job info if parsed
        if state.parsed_job:
            prompt += f"\nParsed Job Info:\n"
            prompt += f"- Title: {state.parsed_job.get('title', 'N/A')}\n"
            prompt += f"- Required Skills: {', '.join(state.parsed_job.get('required_skills', [])[:5])}\n"
            prompt += f"- Experience Level: {state.parsed_job.get('experience_level', 'N/A')}\n"
        
        prompt += """

Available Actions:
you are a highly distuingshed recruiter and you are looking for the best candidates for the job.Given the job description, you should strictly search for the best candidates that allign with the job requirements.
take appropriate actions if any of the required parameters is not found in the job description.Cover the entire spectrum instead of being biased.
example:
if school prefernce is not given choose go through the whole ribbon from the decent school to well elite schools.
Availaible actions:
1. parse_job - Parse the job description to extract requirements (only if not yet parsed)
2. search - Search for candidates on LinkedIn (only if job is parsed)
3. stop - Stop and return results (when candidates found or after errors)

Decision Rules:
- If job not parsed yet: choose "parse_job"
- If job parsed but search not attempted: choose "search"
- If search attempted and succeeded with candidates: choose "stop"
- If search attempted but failed: choose "stop" (we'll handle retry logic externally)
- If already taken more than 2 actions: choose "stop"

Respond ONLY with valid JSON in this format (no markdown):
{
    "action": "parse_job" | "search" | "stop",
    "reasoning": "Brief explanation of why this action was chosen"
}
"""
        
        return prompt