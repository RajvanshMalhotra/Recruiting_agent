import json
from infra.cache import RedisCache
from pathlib import Path

class LLMScorer:
    def __init__(self, llm):
        self.llm = llm
        self.cache = RedisCache(ttl=86400)
        self.rubric = Path("agent/prompts/scoring_rubric.txt").read_text()

    def score(self, profile_data, job_requirements):
        key = f"score:{hash(json.dumps(profile_data))}:{hash(json.dumps(job_requirements))}"
        cached = self.cache.get(key)
        if cached:
            return cached

        prompt = f"""
PROFILE:
{json.dumps(profile_data, indent=2)}

JOB:
{json.dumps(job_requirements, indent=2)}

{self.rubric}
"""

        response = self.llm.invoke(prompt)
        scores = json.loads(response)

        self.cache.set(key, scores)
        return scores
