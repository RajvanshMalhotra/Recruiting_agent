# # Search tool

# import json
# import http.client
# import urllib.parse
# import logging
# from infra.cache import RedisCache
# from tools.rate_limiter import RateLimiter

# logger = logging.getLogger(__name__)

# RAPIDAPI_HOST = "google-search74.p.rapidapi.com"

# class LinkedInSearchTool:
#     def __init__(self, api_key: str):
#         self.api_key = api_key
#         self.cache = RedisCache(ttl=86400)
#         self.rate_limiter = RateLimiter(min_interval_seconds=1.2)

#     def run(self, parsed_job, max_results=10):
#         query = self._build_query(parsed_job)
#         cache_key = f"linkedin_search:{query}"

#         cached = self.cache.get(cache_key)
#         if cached:
#             return cached

#         self.rate_limiter.wait_if_needed()

#         try:
#             conn = http.client.HTTPSConnection(RAPIDAPI_HOST)
#             headers = {
#                 "x-rapidapi-key": self.api_key,
#                 "x-rapidapi-host": RAPIDAPI_HOST
#             }

#             encoded_query = urllib.parse.quote(query)
#             endpoint = f"/?query={encoded_query}&limit={max_results * 2}"
#             conn.request("GET", endpoint, headers=headers)

#             res = conn.getresponse()
#             if res.status != 200:
#                 logger.error(f"Search API error: {res.status}")
#                 return []

#             data = json.loads(res.read().decode())
#             urls = []

#             for r in data.get("results", []):
#                 url = r.get("url", "")
#                 if "linkedin.com/in/" in url:
#                     clean = url.split("?")[0]
#                     linkedin_id = clean.split("linkedin.com/in/")[-1].strip("/")
#                     urls.append({
#                         "url": clean,
#                         "linkedin_id": linkedin_id
#                     })

#             result = urls[:max_results]
#             self.cache.set(cache_key, result)
#             return result

#         except Exception as e:
#             logger.exception(f"LinkedIn search failed: {e}")
#             return []

#     def _build_query(self, parsed_job):
#         # Keep it simple + deterministic (important for caching)
#         return f"site:linkedin.com/in {parsed_job.text}"
# v2

import json
import http.client
import urllib.parse
import logging
from typing import List, Dict, Set
from dataclasses import dataclass
import anthropic

logger = logging.getLogger(__name__)

RAPIDAPI_HOST = "google-search74.p.rapidapi.com"

@dataclass
class SearchStrategy:
    query: str
    reasoning: str
    priority: int

class AgenticLinkedInSearchTool:
    def __init__(self, api_key: str, anthropic_api_key: str, cache, rate_limiter):
        self.api_key = api_key
        self.anthropic_client = anthropic.Anthropic(api_key=anthropic_api_key)
        self.cache = cache
        self.rate_limiter = rate_limiter
        
    def run(self, parsed_job, max_results=10, max_iterations=3):
        """
        Agentic search that uses AI to dynamically generate and refine search strategies
        """
        all_candidates = {}
        seen_urls = set()
        search_history = []
        
        for iteration in range(max_iterations):
            logger.info(f"Search iteration {iteration + 1}/{max_iterations}")
            
            # AI generates next search strategy based on job description and past results
            strategy = self._ai_generate_strategy(
                parsed_job=parsed_job,
                iteration=iteration,
                search_history=search_history,
                found_count=len(all_candidates)
            )
            
            if not strategy:
                logger.info("AI decided to stop searching")
                break
            
            logger.info(f"Strategy: {strategy.reasoning}")
            logger.info(f"Query: {strategy.query}")
            
            # Execute search
            results = self._execute_search(strategy.query, max_results)
            new_results = [r for r in results if r['url'] not in seen_urls]
            
            # Track what we found
            search_history.append({
                'iteration': iteration + 1,
                'query': strategy.query,
                'reasoning': strategy.reasoning,
                'results_count': len(new_results)
            })
            
            if not new_results:
                logger.info(f"No new results in iteration {iteration + 1}")
                # Let AI decide if it wants to try a different approach
                continue
            
            # Add new candidates
            for candidate in new_results:
                seen_urls.add(candidate['url'])
                all_candidates[candidate['url']] = {
                    **candidate,
                    'search_reasoning': strategy.reasoning,
                    'iteration': iteration + 1
                }
            
            logger.info(f"Found {len(new_results)} new candidates")
            
            # AI evaluates if we should continue
            if len(all_candidates) >= max_results * 2:
                should_continue = self._ai_evaluate_progress(
                    parsed_job=parsed_job,
                    candidates_found=len(all_candidates),
                    search_history=search_history
                )
                if not should_continue:
                    logger.info("AI determined sufficient candidates found")
                    break
        
        # AI ranks final candidates
        ranked = self._ai_rank_candidates(
            candidates=list(all_candidates.values()),
            parsed_job=parsed_job,
            max_results=max_results
        )
        
        return ranked
    
    def _ai_generate_strategy(self, parsed_job, iteration, search_history, found_count) -> SearchStrategy:
        """
        Use Claude to generate next search strategy dynamically
        """
        cache_key = f"strategy:{hash(str(parsed_job.__dict__))}:{iteration}:{found_count}"
        cached = self.cache.get(cache_key)
        if cached:
            return SearchStrategy(**json.loads(cached))
        
        prompt = self._build_strategy_prompt(parsed_job, iteration, search_history, found_count)
        
        try:
            response = self.anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            text = response.content[0].text.strip()
            
            # Parse JSON response
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
            
            data = json.loads(text)
            
            if data.get('stop_searching'):
                return None
            
            strategy = SearchStrategy(
                query=data['query'],
                reasoning=data['reasoning'],
                priority=data.get('priority', 5)
            )
            
            self.cache.set(cache_key, json.dumps(data))
            return strategy
            
        except Exception as e:
            logger.exception(f"AI strategy generation failed: {e}")
            # Fallback to simple query
            return SearchStrategy(
                query=f"site:linkedin.com/in {getattr(parsed_job, 'text', '')[:100]}",
                reasoning="Fallback search",
                priority=10
            )
    
    def _build_strategy_prompt(self, parsed_job, iteration, search_history, found_count):
        """
        Build prompt for AI to generate search strategy
        """
        job_info = self._serialize_job(parsed_job)
        history_text = "\n".join([
            f"- Iteration {h['iteration']}: '{h['query']}' ({h['results_count']} results) - {h['reasoning']}"
            for h in search_history
        ])
        
        return f"""You are an expert recruiter designing LinkedIn search queries to find the best candidates.

JOB DESCRIPTION:
{job_info}

SEARCH HISTORY:
{history_text if history_text else "No previous searches"}

CANDIDATES FOUND SO FAR: {found_count}
CURRENT ITERATION: {iteration + 1}/3

Your task: Generate the MOST EFFECTIVE LinkedIn search query for this iteration.

GUIDELINES:
- All queries must start with "site:linkedin.com/in" to search LinkedIn profiles
- Focus on different aspects each iteration (titles, skills, companies, adjacent roles)
- Avoid repeating similar queries from search history
- Think creatively about alternative ways to find qualified candidates
- Consider adjacent roles, alternative titles, related skills, target companies
- Keep queries concise (3-7 key terms work best)

If you believe we have enough candidates or further searching won't help, set "stop_searching": true

Respond ONLY with valid JSON in this format:
{{
    "query": "site:linkedin.com/in <your optimized search terms>",
    "reasoning": "Why this search will find good candidates",
    "priority": 1-10,
    "stop_searching": false
}}"""
    
    def _ai_evaluate_progress(self, parsed_job, candidates_found, search_history) -> bool:
        """
        AI evaluates if we should continue searching
        """
        job_info = self._serialize_job(parsed_job)
        
        prompt = f"""You are evaluating a recruitment search progress.

JOB: {job_info}
CANDIDATES FOUND: {candidates_found}
SEARCH ITERATIONS: {len(search_history)}

Recent searches:
{json.dumps(search_history[-3:], indent=2)}

Should we continue searching for more candidates?
- We have {candidates_found} candidates so far
- Consider if we're still finding diverse, relevant candidates
- Consider if search space is exhausted

Respond ONLY with valid JSON:
{{
    "continue_searching": true/false,
    "reasoning": "Your explanation"
}}"""
        
        try:
            response = self.anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}]
            )
            
            text = response.content[0].text.strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            
            data = json.loads(text)
            logger.info(f"AI evaluation: {data['reasoning']}")
            return data.get('continue_searching', True)
            
        except Exception as e:
            logger.exception(f"AI evaluation failed: {e}")
            return True  # Continue by default
    
    def _ai_rank_candidates(self, candidates, parsed_job, max_results) -> List[Dict]:
        """
        AI ranks candidates by relevance
        """
        job_info = self._serialize_job(parsed_job)
        
        # Create candidate summaries for AI
        candidate_summaries = []
        for i, c in enumerate(candidates):
            candidate_summaries.append({
                'index': i,
                'linkedin_id': c['linkedin_id'],
                'title': c.get('title', '')[:150],
                'snippet': c.get('snippet', '')[:300],
                'found_via': c.get('search_reasoning', '')
            })
        
        prompt = f"""You are an expert recruiter ranking candidates for a job.

JOB REQUIREMENTS:
{job_info}

CANDIDATES (showing profile title and snippet):
{json.dumps(candidate_summaries, indent=2)}

Rank ALL candidates by relevance to the job (0-100 score).
Consider: title match, skills match, experience indicators, career trajectory.

Respond ONLY with valid JSON:
{{
    "rankings": [
        {{"index": 0, "score": 95, "reasoning": "why this candidate is relevant"}},
        ...
    ]
}}"""
        
        try:
            response = self.anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            text = response.content[0].text.strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            
            data = json.loads(text)
            rankings = {r['index']: r for r in data['rankings']}
            
            # Apply scores to candidates
            for i, candidate in enumerate(candidates):
                rank_data = rankings.get(i, {'score': 50, 'reasoning': 'Not ranked'})
                candidate['relevance_score'] = rank_data['score']
                candidate['ai_reasoning'] = rank_data['reasoning']
            
            return sorted(candidates, key=lambda c: c['relevance_score'], reverse=True)[:max_results]
            
        except Exception as e:
            logger.exception(f"AI ranking failed: {e}")
            # Fallback: return in original order
            return candidates[:max_results]
    
    def _serialize_job(self, parsed_job) -> str:
        """
        Convert job object to readable text for AI
        """
        parts = []
        for attr in dir(parsed_job):
            if not attr.startswith('_'):
                value = getattr(parsed_job, attr, None)
                if value and not callable(value):
                    parts.append(f"{attr}: {value}")
        return "\n".join(parts) if parts else str(parsed_job)
    
    def _execute_search(self, query: str, max_results: int) -> List[Dict]:
        """
        Execute a single search query
        """
        cache_key = f"linkedin_search:{query}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached
        
        self.rate_limiter.wait_if_needed()
        
        try:
            conn = http.client.HTTPSConnection(RAPIDAPI_HOST)
            headers = {
                "x-rapidapi-key": self.api_key,
                "x-rapidapi-host": RAPIDAPI_HOST
            }
            
            encoded_query = urllib.parse.quote(query)
            endpoint = f"/?query={encoded_query}&limit={max_results * 2}"
            conn.request("GET", endpoint, headers=headers)
            
            res = conn.getresponse()
            if res.status != 200:
                logger.error(f"Search API error: {res.status}")
                return []
            
            data = json.loads(res.read().decode())
            urls = []
            
            for r in data.get("results", []):
                url = r.get("url", "")
                if "linkedin.com/in/" in url:
                    clean = url.split("?")[0]
                    linkedin_id = clean.split("linkedin.com/in/")[-1].strip("/")
                    urls.append({
                        "url": clean,
                        "linkedin_id": linkedin_id,
                        "title": r.get("title", ""),
                        "snippet": r.get("description", "")
                    })
            
            result = urls[:max_results]
            self.cache.set(cache_key, result)
            return result
            
        except Exception as e:
            logger.exception(f"LinkedIn search failed: {e}")
            return []


# Usage example
"""
from infra.cache import RedisCache
from tools.rate_limiter import RateLimiter

cache = RedisCache(ttl=86400)
rate_limiter = RateLimiter(min_interval_seconds=1.2)

agent = AgenticLinkedInSearchTool(
    api_key="your_rapidapi_key",
    anthropic_api_key="your_anthropic_key",
    cache=cache,
    rate_limiter=rate_limiter
)

results = agent.run(parsed_job, max_results=10, max_iterations=3)

for candidate in results:
    print(f"\n{candidate['linkedin_id']} - Score: {candidate['relevance_score']}")
    print(f"  AI Reasoning: {candidate['ai_reasoning']}")
    print(f"  Found via: {candidate['search_reasoning']}")
"""