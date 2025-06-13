# # Core agent functionality
# from agent.state import AgentState
# from agent.brain import RecruiterBrain
# from agent.router import ActionRouter
# from infra.cache import RedisCache
# import json
# import os
# import requests
# import http.client
# import urllib.parse
# from dotenv import load_dotenv

# # Load environment variables
# load_dotenv()

# GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
# RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")

# # Default elite schools list (user can override)
# ELITE_SCHOOLS = [
#     "MIT", "Stanford", "Harvard", "Carnegie Mellon", "UC Berkeley",
#     "Caltech", "Princeton", "Yale", "Columbia", "Cornell"
# ]


# class GeminiModel:
#     """Direct REST API wrapper for Gemini"""
#     def __init__(self, model_name="gemini-1.5-flash"):
#         self.model_name = model_name
#         self.api_key = GEMINI_API_KEY
#         self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"
    
#     def generate_content(self, prompt):
#         """Generate content using direct REST API call"""
#         url = f"{self.base_url}/{self.model_name}:generateContent"
        
#         headers = {
#             "Content-Type": "application/json",
#             "x-goog-api-key": self.api_key
#         }
        
#         payload = {
#             "contents": [{
#                 "parts": [{"text": prompt}]
#             }]
#         }
        
#         response = requests.post(url, json=payload, headers=headers)
        
#         if response.status_code != 200:
#             raise Exception(f"Gemini API error: {response.status_code} - {response.text}")
        
#         data = response.json()
        
#         if "candidates" in data and len(data["candidates"]) > 0:
#             candidate = data["candidates"][0]
#             if "content" in candidate and "parts" in candidate["content"]:
#                 text = "".join(part.get("text", "") for part in candidate["content"]["parts"])
#                 return type("Response", (), {"text": text})()
        
#         raise Exception(f"Unexpected API response format: {data}")


# def get_gemini_model(model_name=None):
#     """Get a Gemini model using direct REST API"""
#     if model_name is None:
#         model_name = os.getenv("GEMINI_MODEL_NAME", "gemini-1.5-flash")
#     return GeminiModel(model_name)


# class SearchPreferences:
#     """User-configurable search preferences"""
#     def __init__(self, prefer_elite_schools=False, elite_schools=None, 
#                  preferred_locations=None, experience_levels=None):
#         self.prefer_elite_schools = prefer_elite_schools
#         self.elite_schools = elite_schools or ELITE_SCHOOLS
#         self.preferred_locations = preferred_locations or []
#         self.experience_levels = experience_levels or ["entry", "mid", "senior"]


# class JobParser:
#     """Uses Gemini to parse and extract job info"""
#     def __init__(self):
#         self.model = get_gemini_model()

#     def parse(self, job_description):
#         prompt = (
#             "Parse the following job description into JSON with these keys: "
#             "title (string), required_skills (array), preferred_skills (array), "
#             "experience_level (string: entry/mid/senior), locations (array), "
#             "key_responsibilities (array). Only return valid JSON with no markdown formatting.\n\n"
#             f"{job_description}"
#         )
        
#         try:
#             response = self.model.generate_content(prompt)
#             response_text = response.text.strip()
            
#             # Remove markdown code blocks if present
#             if '```json' in response_text:
#                 response_text = response_text.split('```json')[1].split('```')[0]
#             elif '```' in response_text:
#                 response_text = response_text.split('```')[1].split('```')[0]
            
#             # Parse JSON
#             job_info = json.loads(response_text.strip())
            
#             # Ensure required keys exist
#             job_info.setdefault("title", "")
#             job_info.setdefault("required_skills", [])
#             job_info.setdefault("preferred_skills", [])
#             job_info.setdefault("experience_level", "")
#             job_info.setdefault("locations", [])
#             job_info.setdefault("key_responsibilities", [])
            
#             return job_info
#         except Exception as e:
#             print(f"Error parsing job description: {e}")
#             return {
#                 "title": "",
#                 "required_skills": [],
#                 "preferred_skills": [],
#                 "experience_level": "",
#                 "locations": [],
#                 "key_responsibilities": []
#             }


# class LinkedInSearchTool:
#     """Search and enrich LinkedIn profiles"""
#     def __init__(self, api_key, preferences=None):
#         self.api_key = api_key
#         self.preferences = preferences or SearchPreferences()
#         self.search_cache = {}
#         self.profile_cache = {}
        
#     def build_search_query(self, job_info):
#         """Build search query based on job requirements + user preferences"""
#         query_parts = ["site:linkedin.com/in"]
        
#         # Required: Job title/role
#         title = job_info.get("title", "")
#         if title:
#             query_parts.append(f'"{title}"')
        
#         # Optional: Skills (pick top 2-3 required skills)
#         skills = job_info.get("required_skills", [])[:3]
#         if skills:
#             skills_part = " OR ".join(f'"{s}"' for s in skills)
#             query_parts.append(f"({skills_part})")
        
#         # Optional: Locations (if user specified preferences)
#         if self.preferences.preferred_locations:
#             locations = self.preferences.preferred_locations[:2]
#             loc_part = " OR ".join(f'"{loc}"' for loc in locations)
#             query_parts.append(f"({loc_part})")
        
#         # Optional: Elite schools (only if user enabled this preference)
#         if self.preferences.prefer_elite_schools:
#             schools = self.preferences.elite_schools[:3]
#             school_part = " OR ".join(f'"{s}"' for s in schools)
#             query_parts.append(f"({school_part})")
        
#         return " ".join(query_parts)
    
#     def search_linkedin_profiles(self, query, max_results=10):
#         """Search using Google API for LinkedIn profiles"""
#         if query in self.search_cache:
#             print(f"Using cached search results for: {query}")
#             return self.search_cache[query]
        
#         try:
#             conn = http.client.HTTPSConnection("google-search74.p.rapidapi.com")
#             headers = {
#                 "x-rapidapi-key": self.api_key,
#                 "x-rapidapi-host": "google-search74.p.rapidapi.com"
#             }
            
#             encoded_query = urllib.parse.quote(query)
#             conn.request("GET", f"/?query={encoded_query}&limit={max_results*2}", headers=headers)
#             res = conn.getresponse()
            
#             if res.status != 200:
#                 print(f"Google search failed: {res.status}")
#                 return []
            
#             data = json.loads(res.read().decode())
#             profiles = []
            
#             for result in data.get("results", []):
#                 url = result.get("url", "")
#                 if "linkedin.com/in/" in url:
#                     clean_url = url.split("?")[0].rstrip("/")
#                     # Extract basic info from search result
#                     profiles.append({
#                         "url": clean_url,
#                         "title": result.get("title", ""),
#                         "snippet": result.get("description", "")
#                     })
            
#             # Deduplicate by URL and limit
#             seen = set()
#             unique_profiles = []
#             for p in profiles:
#                 if p["url"] not in seen:
#                     seen.add(p["url"])
#                     unique_profiles.append(p)
            
#             unique_profiles = unique_profiles[:max_results]
#             self.search_cache[query] = unique_profiles
#             print(f"Found {len(unique_profiles)} LinkedIn profile URLs")
#             return unique_profiles
            
#         except Exception as e:
#             print(f"Search error: {e}")
#             return []
    
#     def enrich_profile(self, linkedin_url):
#         """Get detailed profile data from LinkedIn URL"""
#         if linkedin_url in self.profile_cache:
#             print(f"Using cached profile for: {linkedin_url}")
#             return self.profile_cache[linkedin_url]
        
#         # Try multiple URL formats
#         url_variants = [
#             linkedin_url,
#             linkedin_url.rstrip('/'),
#             linkedin_url + '/' if not linkedin_url.endswith('/') else linkedin_url[:-1]
#         ]
        
#         # Use the correct endpoint (enrich-lead works, get-linkedin-profile doesn't exist)
#         endpoints_to_try = [
#             "/enrich-lead"
#         ]
        
#         for endpoint_base in endpoints_to_try:
#             for url_variant in url_variants:
#                 try:
#                     conn = http.client.HTTPSConnection("fresh-linkedin-profile-data.p.rapidapi.com")
#                     headers = {
#                         "x-rapidapi-key": self.api_key,
#                         "x-rapidapi-host": "fresh-linkedin-profile-data.p.rapidapi.com"
#                     }
                    
#                     encoded_url = urllib.parse.quote(url_variant, safe='')
#                     endpoint = (
#                         f"{endpoint_base}?linkedin_url={encoded_url}"
#                         "&include_skills=true"
#                         "&include_certifications=true"
#                         "&include_publications=false"
#                         "&include_honors=false"
#                         "&include_volunteers=false"
#                         "&include_projects=false"
#                         "&include_patents=false"
#                         "&include_courses=false"
#                         "&include_organizations=false"
#                         "&include_profile_status=false"
#                         "&include_company_public_url=true"
#                     )
                    
#                     conn.request("GET", endpoint, headers=headers)
#                     res = conn.getresponse()
                    
#                     if res.status == 200:
#                         response_data = json.loads(res.read().decode())
                        
#                         # Data is nested under 'data' key
#                         data = response_data.get('data', {})
                        
#                         if not data:
#                             print(f"⚠️  Empty data returned for {linkedin_url}")
#                             continue
                        
#                         # Extract profile information using the correct field names
#                         profile = {
#                             "name": data.get("full_name", "Unknown"),
#                             "first_name": data.get("first_name", ""),
#                             "last_name": data.get("last_name", ""),
#                             "headline": data.get("headline", ""),
#                             "location": data.get("location", ""),
#                             "city": data.get("city", ""),
#                             "state": data.get("state", ""),
#                             "country": data.get("country", ""),
#                             "about": data.get("about", ""),
#                             "company": data.get("company", ""),
#                             "job_title": data.get("job_title", ""),
#                             "experiences": data.get("experiences", []),
#                             "educations": data.get("educations", []),
#                             "skills": data.get("skills", []),
#                             "languages": data.get("languages", []),
#                             "connection_count": data.get("connection_count", 0),
#                             "follower_count": data.get("follower_count", 0),
#                             "profile_image_url": data.get("profile_image_url", ""),
#                             "linkedin_url": linkedin_url,
#                             "public_id": data.get("public_id", ""),
#                             "is_premium": data.get("is_premium", False),
#                             "is_verified": data.get("is_verified", False),
#                             "company_info": {
#                                 "company": data.get("company", ""),
#                                 "company_linkedin_url": data.get("company_linkedin_url", ""),
#                                 "company_logo_url": data.get("company_logo_url", ""),
#                                 "company_industry": data.get("company_industry", ""),
#                                 "company_employee_count": data.get("company_employee_count", 0),
#                             }
#                         }
                        
#                         self.profile_cache[linkedin_url] = profile
#                         print(f"✅ Enriched: {profile['name']} - {profile['headline'][:50]}")
#                         return profile
#                     elif res.status != 404:
#                         # Log non-404 errors for debugging
#                         error_data = res.read().decode()
#                         print(f"Non-404 error for {linkedin_url}: {res.status} - {error_data[:100]}")
                        
#                 except Exception as e:
#                     # Continue trying other variants
#                     continue
        
#         # All attempts failed
#         print(f"❌ All enrichment attempts failed for {linkedin_url}")
#         return None
    
#     def run(self, job_info):
#         """Main search workflow: find URLs then enrich them"""
#         if not job_info or not job_info.get("title"):
#             print("Warning: No job title provided, cannot search")
#             return []
        
#         query = self.build_search_query(job_info)
#         print(f"Search query: {query}")
        
#         # Step 1: Find LinkedIn profiles (with basic info from search results)
#         search_results = self.search_linkedin_profiles(query, max_results=10)
        
#         if not search_results:
#             print("No LinkedIn profiles found")
#             return []
        
#         # Step 2: Try to enrich profiles, fall back to search result data if enrichment fails
#         candidates = []
#         enrichment_success_count = 0
        
#         for result in search_results:
#             url = result["url"]
#             enriched_profile = self.enrich_profile(url)
            
#             if enriched_profile:
#                 candidates.append(enriched_profile)
#                 enrichment_success_count += 1
#             else:
#                 # Fallback: create basic profile from search result
#                 print(f"⚠️  Using fallback data for {url}")
#                 basic_profile = {
#                     "name": self._extract_name_from_title(result.get("title", "")),
#                     "headline": result.get("snippet", "")[:200],
#                     "location": "",
#                     "skills": [],
#                     "education": [],
#                     "experience": [],
#                     "certifications": [],
#                     "linkedin_url": url,
#                     "summary": result.get("snippet", ""),
#                     "data_source": "search_fallback"  # Flag to indicate limited data
#                 }
#                 candidates.append(basic_profile)
        
#         print(f"\n📊 Results: {enrichment_success_count}/{len(search_results)} profiles enriched")
#         print(f"   {len(search_results) - enrichment_success_count} using fallback data")
#         print(f"   Total candidates: {len(candidates)}")
        
#         return candidates
    
#     def _extract_name_from_title(self, title):
#         """Extract name from Google search result title"""
#         # Titles are usually like: "Name - Position - Company | LinkedIn"
#         if " - " in title:
#             return title.split(" - ")[0].strip()
#         elif " | " in title:
#             return title.split(" | ")[0].strip()
#         return title.strip()


# class RecruiterAgent:
#     """Main recruiting agent that orchestrates the candidate search process"""
#     def __init__(self, preferences=None):
#         self.cache = RedisCache(ttl=1800)
        
#         # Set up preferences (can be customized per job or company)
#         self.preferences = preferences or SearchPreferences(
#             prefer_elite_schools=False,  # User decides this
#             preferred_locations=["San Francisco", "New York", "Remote"]
#         )
        
#         # Initialize tools
#         self.tools = type("Tools", (), {})()
#         self.tools.parser = JobParser()
#         self.tools.search = LinkedInSearchTool(RAPIDAPI_KEY, self.preferences)
#         self.tools.scraper = None  # Future: additional scraping if needed
#         self.tools.scorer = None   # Future: ML-based candidate scoring
#         self.tools.outreach = None # Future: automated outreach
        
#         # Initialize brain and router
#         self.brain = RecruiterBrain(get_gemini_model())
#         self.router = ActionRouter(self.tools)

#     def run(self, job_request):
#         """
#         Main agent logic: parse job and find candidates
        
#         Args:
#             job_request: Dict with 'description' key containing job description text
            
#         Returns:
#             Dict with job info and candidate list
#         """
#         state = AgentState(job_request)

#         while not state.done:
#             # Brain decides next action
#             decision = self.brain.decide(state)
            
#             # Router executes the action
#             self.router.execute(decision, state)
            
#             # Update metrics
#             state.update_metrics()
            
#             # Check termination conditions
#             if decision["action"] == "stop":
#                 state.done = True
#             # Safety limit: prevent infinite loops
#             elif len(state.actions_taken) > 20:
#                 print("Warning: Reached action limit (20), stopping")
#                 state.done = True

#         return state.finalize()



# v2
# Core agent functionality
# from agent.state import AgentState
# from agent.brain import RecruiterBrain
# from agent.router import ActionRouter
# from agent.scorer import CandidateScorer
# from infra.cache import RedisCache
# import json
# import os
# import requests
# import http.client
# import urllib.parse
# from dotenv import load_dotenv

# # Load environment variables
# load_dotenv()

# GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
# RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")

# # Default elite schools list (user can override)
# ELITE_SCHOOLS = [
#     "MIT", "Stanford", "Harvard", "Carnegie Mellon", "UC Berkeley",
#     "Caltech", "Princeton", "Yale", "Columbia", "Cornell"
# ]


# class GeminiModel:
#     """Direct REST API wrapper for Gemini"""
#     def __init__(self, model_name="gemini-1.5-flash"):
#         self.model_name = model_name
#         self.api_key = GEMINI_API_KEY
#         self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"
    
#     def generate_content(self, prompt):
#         """Generate content using direct REST API call"""
#         url = f"{self.base_url}/{self.model_name}:generateContent"
        
#         headers = {
#             "Content-Type": "application/json",
#             "x-goog-api-key": self.api_key
#         }
        
#         payload = {
#             "contents": [{
#                 "parts": [{"text": prompt}]
#             }]
#         }
        
#         response = requests.post(url, json=payload, headers=headers)
        
#         if response.status_code != 200:
#             raise Exception(f"Gemini API error: {response.status_code} - {response.text}")
        
#         data = response.json()
        
#         if "candidates" in data and len(data["candidates"]) > 0:
#             candidate = data["candidates"][0]
#             if "content" in candidate and "parts" in candidate["content"]:
#                 text = "".join(part.get("text", "") for part in candidate["content"]["parts"])
#                 return type("Response", (), {"text": text})()
        
#         raise Exception(f"Unexpected API response format: {data}")


# def get_gemini_model(model_name=None):
#     """Get a Gemini model using direct REST API"""
#     if model_name is None:
#         model_name = os.getenv("GEMINI_MODEL_NAME", "gemini-1.5-flash")
#     return GeminiModel(model_name)


# class SearchPreferences:
#     """User-configurable search preferences"""
#     def __init__(self, prefer_elite_schools=False, elite_schools=None, 
#                  preferred_locations=None, experience_levels=None):
#         self.prefer_elite_schools = prefer_elite_schools
#         self.elite_schools = elite_schools or ELITE_SCHOOLS
#         self.preferred_locations = preferred_locations or []
#         self.experience_levels = experience_levels or ["entry", "mid", "senior"]


# class JobParser:
#     """Uses Gemini to parse and extract job info"""
#     def __init__(self):
#         self.model = get_gemini_model()

#     def parse(self, job_description):
#         prompt = (
#             "Parse the following job description into JSON with these keys: "
#             "title (string), required_skills (array), preferred_skills (array), "
#             "experience_level (string: entry/mid/senior), locations (array), "
#             "key_responsibilities (array). Only return valid JSON with no markdown formatting.\n\n"
#             f"{job_description}"
#         )
        
#         try:
#             response = self.model.generate_content(prompt)
#             response_text = response.text.strip()
            
#             # Remove markdown code blocks if present
#             if '```json' in response_text:
#                 response_text = response_text.split('```json')[1].split('```')[0]
#             elif '```' in response_text:
#                 response_text = response_text.split('```')[1].split('```')[0]
            
#             # Parse JSON
#             job_info = json.loads(response_text.strip())
            
#             # Ensure required keys exist
#             job_info.setdefault("title", "")
#             job_info.setdefault("required_skills", [])
#             job_info.setdefault("preferred_skills", [])
#             job_info.setdefault("experience_level", "")
#             job_info.setdefault("locations", [])
#             job_info.setdefault("key_responsibilities", [])
            
#             return job_info
#         except Exception as e:
#             print(f"Error parsing job description: {e}")
#             return {
#                 "title": "",
#                 "required_skills": [],
#                 "preferred_skills": [],
#                 "experience_level": "",
#                 "locations": [],
#                 "key_responsibilities": []
#             }


# class LinkedInSearchTool:
#     """Search and enrich LinkedIn profiles"""
#     def __init__(self, api_key, preferences=None):
#         self.api_key = api_key
#         self.preferences = preferences or SearchPreferences()
#         self.search_cache = {}
#         self.profile_cache = {}
#         self.scorer = CandidateScorer()  # Each tool has its own scorer
        
#     def build_search_query(self, job_info):
#         """Build search query based on job requirements + user preferences"""
#         query_parts = ["site:linkedin.com/in"]
        
#         # Required: Job title/role - be more specific for entry-level positions
#         title = job_info.get("title", "")
#         experience_level = job_info.get("experience_level", "").lower()
        
#         if title:
#             # For internships/entry-level, add specific keywords
#             if "intern" in title.lower() or experience_level == "entry":
#                 # Add intern/student/graduate keywords
#                 query_parts.append(f'("{title}" OR "student" OR "graduate" OR "seeking internship")')
#             else:
#                 query_parts.append(f'"{title}"')
        
#         # Optional: Skills (pick top 2-3 required skills) - be more selective
#         skills = job_info.get("required_skills", [])[:2]  # Reduced from 3 to 2
#         if skills:
#             # Only use shorter, more specific skills
#             filtered_skills = [s for s in skills if len(s) < 30][:2]
#             if filtered_skills:
#                 skills_part = " OR ".join(f'"{s}"' for s in filtered_skills)
#                 query_parts.append(f"({skills_part})")
        
#         # Optional: Locations (if user specified preferences)
#         if self.preferences.preferred_locations:
#             locations = self.preferences.preferred_locations[:2]
#             loc_part = " OR ".join(f'"{loc}"' for loc in locations)
#             query_parts.append(f"({loc_part})")
        
#         # Optional: Elite schools (only if user enabled this preference)
#         if self.preferences.prefer_elite_schools:
#             schools = self.preferences.elite_schools[:3]
#             school_part = " OR ".join(f'"{s}"' for s in schools)
#             query_parts.append(f"({school_part})")
        
#         return " ".join(query_parts)
    
#     def search_linkedin_profiles(self, query, max_results=10):
#         """Search using Google API for LinkedIn profiles"""
#         if query in self.search_cache:
#             print(f"Using cached search results for: {query}")
#             return self.search_cache[query]
        
#         try:
#             conn = http.client.HTTPSConnection("google-search74.p.rapidapi.com")
#             headers = {
#                 "x-rapidapi-key": self.api_key,
#                 "x-rapidapi-host": "google-search74.p.rapidapi.com"
#             }
            
#             encoded_query = urllib.parse.quote(query)
#             conn.request("GET", f"/?query={encoded_query}&limit={max_results*2}", headers=headers)
#             res = conn.getresponse()
            
#             if res.status != 200:
#                 print(f"Google search failed: {res.status}")
#                 return []
            
#             data = json.loads(res.read().decode())
#             profiles = []
            
#             for result in data.get("results", []):
#                 url = result.get("url", "")
#                 if "linkedin.com/in/" in url:
#                     clean_url = url.split("?")[0].rstrip("/")
#                     # Extract basic info from search result
#                     profiles.append({
#                         "url": clean_url,
#                         "title": result.get("title", ""),
#                         "snippet": result.get("description", "")
#                     })
            
#             # Deduplicate by URL and limit
#             seen = set()
#             unique_profiles = []
#             for p in profiles:
#                 if p["url"] not in seen:
#                     seen.add(p["url"])
#                     unique_profiles.append(p)
            
#             unique_profiles = unique_profiles[:max_results]
#             self.search_cache[query] = unique_profiles
#             print(f"Found {len(unique_profiles)} LinkedIn profile URLs")
#             return unique_profiles
            
#         except Exception as e:
#             print(f"Search error: {e}")
#             return []
    
#     def enrich_profile(self, linkedin_url):
#         """Get detailed profile data from LinkedIn URL"""
#         if linkedin_url in self.profile_cache:
#             print(f"Using cached profile for: {linkedin_url}")
#             return self.profile_cache[linkedin_url]
        
#         # Try multiple URL formats
#         url_variants = [
#             linkedin_url,
#             linkedin_url.rstrip('/'),
#             linkedin_url + '/' if not linkedin_url.endswith('/') else linkedin_url[:-1]
#         ]
        
#         # Use the correct endpoint (enrich-lead works, get-linkedin-profile doesn't exist)
#         endpoints_to_try = [
#             "/enrich-lead"
#         ]
        
#         for endpoint_base in endpoints_to_try:
#             for url_variant in url_variants:
#                 try:
#                     conn = http.client.HTTPSConnection("fresh-linkedin-profile-data.p.rapidapi.com")
#                     headers = {
#                         "x-rapidapi-key": self.api_key,
#                         "x-rapidapi-host": "fresh-linkedin-profile-data.p.rapidapi.com"
#                     }
                    
#                     encoded_url = urllib.parse.quote(url_variant, safe='')
#                     endpoint = (
#                         f"{endpoint_base}?linkedin_url={encoded_url}"
#                         "&include_skills=true"
#                         "&include_certifications=true"
#                         "&include_publications=false"
#                         "&include_honors=false"
#                         "&include_volunteers=false"
#                         "&include_projects=false"
#                         "&include_patents=false"
#                         "&include_courses=false"
#                         "&include_organizations=false"
#                         "&include_profile_status=false"
#                         "&include_company_public_url=true"
#                     )
                    
#                     conn.request("GET", endpoint, headers=headers)
#                     res = conn.getresponse()
                    
#                     if res.status == 200:
#                         response_data = json.loads(res.read().decode())
                        
#                         # Data is nested under 'data' key
#                         data = response_data.get('data', {})
                        
#                         if not data:
#                             print(f"⚠️  Empty data returned for {linkedin_url}")
#                             continue
                        
#                         # Extract profile information using the correct field names
#                         profile = {
#                             "name": data.get("full_name", "Unknown"),
#                             "first_name": data.get("first_name", ""),
#                             "last_name": data.get("last_name", ""),
#                             "headline": data.get("headline", ""),
#                             "location": data.get("location", ""),
#                             "city": data.get("city", ""),
#                             "state": data.get("state", ""),
#                             "country": data.get("country", ""),
#                             "about": data.get("about", ""),
#                             "company": data.get("company", ""),
#                             "job_title": data.get("job_title", ""),
#                             "experiences": data.get("experiences", []),
#                             "educations": data.get("educations", []),
#                             # Fix skills - if it's a string, split it; if list, keep as is
#                             "skills": self._parse_skills(data.get("skills", [])),
#                             "languages": data.get("languages", []),
#                             "connection_count": data.get("connection_count", 0),
#                             "follower_count": data.get("follower_count", 0),
#                             "profile_image_url": data.get("profile_image_url", ""),
#                             "linkedin_url": linkedin_url,
#                             "public_id": data.get("public_id", ""),
#                             "is_premium": data.get("is_premium", False),
#                             "is_verified": data.get("is_verified", False),
#                             "company_info": {
#                                 "company": data.get("company", ""),
#                                 "company_linkedin_url": data.get("company_linkedin_url", ""),
#                                 "company_logo_url": data.get("company_logo_url", ""),
#                                 "company_industry": data.get("company_industry", ""),
#                                 "company_employee_count": data.get("company_employee_count", 0),
#                             }
#                         }
                        
#                         self.profile_cache[linkedin_url] = profile
#                         print(f"✅ Enriched: {profile['name']} - {profile['headline'][:50]}")
#                         return profile
#                     elif res.status != 404:
#                         # Log non-404 errors for debugging
#                         error_data = res.read().decode()
#                         print(f"Non-404 error for {linkedin_url}: {res.status} - {error_data[:100]}")
                        
#                 except Exception as e:
#                     # Continue trying other variants
#                     continue
        
#         # All attempts failed
#         print(f"❌ All enrichment attempts failed for {linkedin_url}")
#         return None
    
#     def run(self, job_info):
#         """Main search workflow: find URLs then enrich them"""
#         if not job_info or not job_info.get("title"):
#             print("Warning: No job title provided, cannot search")
#             return []
        
#         query = self.build_search_query(job_info)
#         print(f"Search query: {query}")
        
#         # Step 1: Find LinkedIn profiles (with basic info from search results)
#         search_results = self.search_linkedin_profiles(query, max_results=20)  # Get more to filter
        
#         if not search_results:
#             print("No LinkedIn profiles found")
#             return []
        
#         # Step 2: Try to enrich profiles, fall back to search result data if enrichment fails
#         all_profiles = []
#         enrichment_success_count = 0
        
#         for result in search_results:
#             url = result["url"]
#             enriched_profile = self.enrich_profile(url)
            
#             if enriched_profile:
#                 all_profiles.append(enriched_profile)
#                 enrichment_success_count += 1
#             else:
#                 # Fallback: create basic profile from search result
#                 print(f"⚠️  Using fallback data for {url}")
#                 basic_profile = {
#                     "name": self._extract_name_from_title(result.get("title", "")),
#                     "headline": result.get("snippet", "")[:200],
#                     "location": "",
#                     "skills": [],
#                     "educations": [],
#                     "experiences": [],
#                     "certifications": [],
#                     "linkedin_url": url,
#                     "about": result.get("snippet", ""),
#                     "data_source": "search_fallback"
#                 }
#                 all_profiles.append(basic_profile)
        
#         # Step 3: Score candidates using comprehensive rubric
#         print(f"\n📊 Scoring {len(all_profiles)} candidates using rubric...")
#         scored_candidates = []
        
#         for candidate in all_profiles:
#             # Get comprehensive score
#             score_result = self.scorer.score_candidate(candidate, job_info)
            
#             # Add scoring info to candidate
#             candidate["_score"] = score_result["total_score"]
#             candidate["_grade"] = score_result["grade"]
#             candidate["_score_breakdown"] = score_result["breakdown"]
#             candidate["_score_reasons"] = score_result["reasons"]
            
#             scored_candidates.append(candidate)
        
#         # Sort by score (highest first)
#         scored_candidates.sort(key=lambda x: x.get("_score", 0), reverse=True)
        
#         # Filter: only keep candidates with score >= 35 (grade C or better)
#         filtered_candidates = [c for c in scored_candidates if c.get("_score", 0) >= 35]
        
#         print(f"\n📊 Scoring Results:")
#         print(f"   • Total profiles scored: {len(all_profiles)}")
#         print(f"   • Passed threshold (≥35): {len(filtered_candidates)}")
#         print(f"   • Enrichment success: {enrichment_success_count}/{len(search_results)}")
        
#         if filtered_candidates:
#             print(f"\n   🏆 Top 5 Matches:")
#             for i, c in enumerate(filtered_candidates[:5], 1):
#                 print(f"   {i}. {c['name']:<30} | Score: {c['_score']:.1f}/100 | {c['_grade']}")
        
#         return filtered_candidates
    
#     def _filter_candidates(self, candidates, job_info):
#         """Filter candidates based on job requirements"""
#         experience_level = job_info.get("experience_level", "").lower()
#         required_skills = [s.lower() for s in job_info.get("required_skills", [])]
        
#         filtered = []
        
#         for candidate in candidates:
#             score = 0
#             reasons = []
            
#             # Check experience level
#             if experience_level in ["entry", "intern"]:
#                 # For interns/entry-level, prefer recent graduates or current students
#                 if self._is_recent_graduate_or_student(candidate):
#                     score += 3
#                     reasons.append("Recent grad/student")
                
#                 # Penalize if they have extensive senior experience
#                 if self._has_senior_experience(candidate):
#                     score -= 2
#                     reasons.append("Senior experience (may be overqualified)")
            
#             # Check skills match
#             candidate_skills_text = self._get_candidate_skills_text(candidate).lower()
#             matching_skills = [s for s in required_skills if s in candidate_skills_text]
            
#             if matching_skills:
#                 score += len(matching_skills)
#                 reasons.append(f"Matches {len(matching_skills)} required skills")
            
#             # Check headline/title relevance
#             headline = candidate.get("headline", "").lower()
#             title = job_info.get("title", "").lower()
            
#             # For interns, check if headline mentions student/intern/seeking
#             if experience_level in ["entry", "intern"]:
#                 intern_keywords = ["intern", "student", "graduate", "seeking", "looking for"]
#                 if any(kw in headline for kw in intern_keywords):
#                     score += 2
#                     reasons.append("Seeking opportunities")
            
#             # Check title match
#             title_keywords = title.split()[:3]  # First 3 words of job title
#             if any(kw in headline for kw in title_keywords if len(kw) > 3):
#                 score += 1
#                 reasons.append("Title match")
            
#             # Add candidate with score
#             if score > 0:  # Only include if any positive match
#                 candidate["_match_score"] = score
#                 candidate["_match_reasons"] = reasons
#                 filtered.append(candidate)
        
#         # Sort by score (highest first)
#         filtered.sort(key=lambda x: x.get("_match_score", 0), reverse=True)
        
#         # Print filtering results
#         print(f"\n   Top matches:")
#         for i, c in enumerate(filtered[:5], 1):
#             print(f"   {i}. {c['name']} (score: {c['_match_score']}) - {', '.join(c['_match_reasons'])}")
        
#         return filtered
    
#     def _is_recent_graduate_or_student(self, candidate):
#         """Check if candidate is a recent graduate or current student"""
#         educations = candidate.get("educations", [])
#         current_year = 2025
        
#         for edu in educations:
#             # Check if currently studying (no end year or recent end year)
#             end_year = edu.get("end_year")
#             degree = edu.get("degree", "").lower()
            
#             # Current student (no end year but has start year)
#             if not end_year and edu.get("start_year"):
#                 return True
            
#             # Recent graduate (graduated in last 3 years)
#             if end_year and isinstance(end_year, int):
#                 if current_year - end_year <= 3:
#                     return True
            
#             # Bachelor's degree is a good signal for entry-level
#             if "bachelor" in degree or "b.s" in degree or "b.a" in degree:
#                 if not end_year or (end_year and current_year - end_year <= 3):
#                     return True
        
#         return False
    
#     def _has_senior_experience(self, candidate):
#         """Check if candidate has senior-level experience"""
#         experiences = candidate.get("experiences", [])
#         headline = candidate.get("headline", "").lower()
        
#         # Check headline for senior keywords
#         senior_keywords = ["director", "vp", "head of", "senior", "lead", "principal", "chief"]
#         if any(kw in headline for kw in senior_keywords):
#             return True
        
#         # Check experience duration and titles
#         total_years = 0
#         for exp in experiences:
#             title = exp.get("title", "").lower()
            
#             # Senior titles
#             if any(kw in title for kw in senior_keywords):
#                 return True
            
#             # Parse duration
#             duration_str = exp.get("duration", "")
#             if "yr" in duration_str:
#                 try:
#                     years = int(duration_str.split("yr")[0].strip().split()[-1])
#                     total_years += years
#                 except:
#                     pass
        
#         # If total experience is more than 8 years, likely senior
#         if total_years > 8:
#             return True
        
#         return False
    
#     def _get_candidate_skills_text(self, candidate):
#         """Get all skills-related text for matching"""
#         text_parts = []
        
#         # Skills list
#         skills = candidate.get("skills", [])
#         if skills:
#             text_parts.extend(skills)
        
#         # Headline
#         headline = candidate.get("headline", "")
#         if headline:
#             text_parts.append(headline)
        
#         # About section
#         about = candidate.get("about", "")
#         if about:
#             text_parts.append(about)
        
#         # Recent experience descriptions
#         experiences = candidate.get("experiences", [])[:2]
#         for exp in experiences:
#             if exp.get("description"):
#                 text_parts.append(exp["description"])
#             if exp.get("skills"):
#                 text_parts.append(exp["skills"])
        
#         return " ".join(text_parts)
    
#     def _extract_name_from_title(self, title):
#         """Extract name from Google search result title"""
#         # Titles are usually like: "Name - Position - Company | LinkedIn"
#         if " - " in title:
#             return title.split(" - ")[0].strip()
#         elif " | " in title:
#             return title.split(" | ")[0].strip()
#         return title.strip()
    
#     def _parse_skills(self, skills_data):
#         """Parse skills data which might be string or list"""
#         if isinstance(skills_data, list):
#             # If it's already a list, return it
#             return skills_data
#         elif isinstance(skills_data, str):
#             # If it's a string, try to parse it intelligently
#             if '|' in skills_data:
#                 return [s.strip() for s in skills_data.split('|')]
#             elif ',' in skills_data and len(skills_data) > 50:
#                 # Likely comma-separated
#                 return [s.strip() for s in skills_data.split(',')]
#             else:
#                 # Single skill or unparseable
#                 return [skills_data] if skills_data else []
#         return []


# class RecruiterAgent:
#     """Main recruiting agent that orchestrates the candidate search process"""
#     def __init__(self, preferences=None):
#         self.cache = RedisCache(ttl=1800)
        
#         # Set up preferences (can be customized per job or company)
#         self.preferences = preferences or SearchPreferences(
#             prefer_elite_schools=False,  # User decides this
#             preferred_locations=["San Francisco", "New York", "Remote"]
#         )
        
#         # Initialize tools
#         self.tools = type("Tools", (), {})()
#         self.tools.parser = JobParser()
#         self.tools.search = LinkedInSearchTool(RAPIDAPI_KEY, self.preferences)
#         self.tools.scorer = CandidateScorer()  # Add scorer
#         self.tools.scraper = None  # Future: additional scraping if needed
#         self.tools.outreach = None # Future: automated outreach
        
#         # Initialize brain and router
#         self.brain = RecruiterBrain(get_gemini_model())
#         self.router = ActionRouter(self.tools)

#     def run(self, job_request):
#         """
#         Main agent logic: parse job and find candidates
        
#         Args:
#             job_request: Dict with 'description' key containing job description text
            
#         Returns:
#             Dict with job info and candidate list
#         """
#         state = AgentState(job_request)

#         while not state.done:
#             # Brain decides next action
#             decision = self.brain.decide(state)
            
#             # Router executes the action
#             self.router.execute(decision, state)
            
#             # Update metrics
#             state.update_metrics()
            
#             # Check termination conditions
#             if decision["action"] == "stop":
#                 state.done = True
#             # Safety limit: prevent infinite loops
#             elif len(state.actions_taken) > 20:
#                 print("Warning: Reached action limit (20), stopping")
#                 state.done = True

#         return state.finalize()

# v3
# Core agent functionality
# from agent.state import AgentState
# from agent.brain import RecruiterBrain
# from agent.router import ActionRouter
# from agent.scorer import CandidateScorer
# from infra.cache import RedisCache
# import json
# import os
# import requests
# import http.client
# import urllib.parse
# from dotenv import load_dotenv

# # Load environment variables
# load_dotenv()

# GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
# RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")

# # Default elite schools list (user can override)
# ELITE_SCHOOLS = [
#     "MIT", "Stanford", "Harvard", "Carnegie Mellon", "UC Berkeley",
#     "Caltech", "Princeton", "Yale", "Columbia", "Cornell"
# ]


# class GeminiModel:
#     """Direct REST API wrapper for Gemini"""
#     def __init__(self, model_name="gemini-1.5-flash"):
#         self.model_name = model_name
#         self.api_key = GEMINI_API_KEY
#         self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"
    
#     def generate_content(self, prompt):
#         """Generate content using direct REST API call"""
#         url = f"{self.base_url}/{self.model_name}:generateContent"
        
#         headers = {
#             "Content-Type": "application/json",
#             "x-goog-api-key": self.api_key
#         }
        
#         payload = {
#             "contents": [{
#                 "parts": [{"text": prompt}]
#             }]
#         }
        
#         response = requests.post(url, json=payload, headers=headers)
        
#         if response.status_code != 200:
#             raise Exception(f"Gemini API error: {response.status_code} - {response.text}")
        
#         data = response.json()
        
#         if "candidates" in data and len(data["candidates"]) > 0:
#             candidate = data["candidates"][0]
#             if "content" in candidate and "parts" in candidate["content"]:
#                 text = "".join(part.get("text", "") for part in candidate["content"]["parts"])
#                 return type("Response", (), {"text": text})()
        
#         raise Exception(f"Unexpected API response format: {data}")


# def get_gemini_model(model_name=None):
#     """Get a Gemini model using direct REST API"""
#     if model_name is None:
#         model_name = os.getenv("GEMINI_MODEL_NAME", "gemini-1.5-flash")
#     return GeminiModel(model_name)


# class SearchPreferences:
#     """
#     User-configurable search preferences
    
#     These preferences control SEARCH FILTERING only:
#     - prefer_elite_schools: Filter search results by elite schools
#     - use_location_filter: Filter search results by preferred locations
    
#     Note: If filters are disabled (default), scoring still happens based on job requirements
#     """
#     def __init__(self, prefer_elite_schools=False, elite_schools=None, 
#                  use_location_filter=False, preferred_locations=None):
#         # Elite school filter
#         self.prefer_elite_schools = prefer_elite_schools
#         self.elite_schools = elite_schools if (prefer_elite_schools and elite_schools) else []
        
#         # Location filter (optional, default disabled)
#         self.use_location_filter = use_location_filter
#         self.preferred_locations = [loc for loc in (preferred_locations or []) if loc and loc.strip()] if use_location_filter else []


# class JobParser:
#     """Uses Gemini to parse and extract job info"""
#     def __init__(self):
#         self.model = get_gemini_model()

#     def parse(self, job_description):
#         prompt = (
#             "Parse the following job description into JSON with these keys: "
#             "title (string), required_skills (array), preferred_skills (array), "
#             "experience_level (string: entry/mid/senior), locations (array), "
#             "key_responsibilities (array). Only return valid JSON with no markdown formatting.\n\n"
#             f"{job_description}"
#         )
        
#         try:
#             response = self.model.generate_content(prompt)
#             response_text = response.text.strip()
            
#             # Remove markdown code blocks if present
#             if '```json' in response_text:
#                 response_text = response_text.split('```json')[1].split('```')[0]
#             elif '```' in response_text:
#                 response_text = response_text.split('```')[1].split('```')[0]
            
#             # Parse JSON
#             job_info = json.loads(response_text.strip())
            
#             # Ensure required keys exist
#             job_info.setdefault("title", "")
#             job_info.setdefault("required_skills", [])
#             job_info.setdefault("preferred_skills", [])
#             job_info.setdefault("experience_level", "")
#             job_info.setdefault("locations", [])
#             job_info.setdefault("key_responsibilities", [])
            
#             return job_info
#         except Exception as e:
#             print(f"Error parsing job description: {e}")
#             return {
#                 "title": "",
#                 "required_skills": [],
#                 "preferred_skills": [],
#                 "experience_level": "",
#                 "locations": [],
#                 "key_responsibilities": []
#             }


# class LinkedInSearchTool:
#     """Search and enrich LinkedIn profiles"""
#     def __init__(self, api_key, preferences=None):
#         self.api_key = api_key
#         self.preferences = preferences or SearchPreferences()
#         self.search_cache = {}
#         self.profile_cache = {}
#         self.scorer = CandidateScorer()  # Each tool has its own scorer
        
#     def build_search_query(self, job_info):
#         """Build search query based on job requirements"""
#         query_parts = ["site:linkedin.com/in"]
        
#         # Required: Job title/role - be more specific for entry-level positions
#         title = job_info.get("title", "")
#         experience_level = job_info.get("experience_level", "").lower()
        
#         if title:
#             # For internships/entry-level, add specific keywords
#             if "intern" in title.lower() or experience_level == "entry":
#                 query_parts.append(f'("{title}" OR "student" OR "graduate" OR "seeking internship")')
#             else:
#                 query_parts.append(f'"{title}"')
        
#         # Optional: Skills (pick top 2 required skills) - be more selective
#         skills = job_info.get("required_skills", [])[:2]
#         if skills:
#             # Only use shorter, more specific skills
#             filtered_skills = [s for s in skills if len(s) < 30][:2]
#             if filtered_skills:
#                 skills_part = " OR ".join(f'"{s}"' for s in filtered_skills)
#                 query_parts.append(f"({skills_part})")
        
#         # Optional: Location filter (ONLY if explicitly enabled in preferences)
#         if self.preferences.use_location_filter and self.preferences.preferred_locations:
#             valid_locations = [loc for loc in self.preferences.preferred_locations if loc and loc.strip()]
#             if valid_locations:
#                 locations = valid_locations[:2]
#                 loc_part = " OR ".join(f'"{loc}"' for loc in locations)
#                 query_parts.append(f"({loc_part})")
        
#         # Optional: Elite schools (ONLY if explicitly enabled in preferences)
#         if self.preferences.prefer_elite_schools and self.preferences.elite_schools:
#             valid_schools = [s for s in self.preferences.elite_schools if s and s.strip()]
#             if valid_schools:
#                 schools = valid_schools[:3]
#                 school_part = " OR ".join(f'"{s}"' for s in schools)
#                 query_parts.append(f"({school_part})")
        
#         return " ".join(query_parts)
    
#     def search_linkedin_profiles(self, query, max_results=10):
#         """Search using Google API for LinkedIn profiles"""
#         if query in self.search_cache:
#             print(f"Using cached search results for: {query}")
#             return self.search_cache[query]
        
#         try:
#             conn = http.client.HTTPSConnection("google-search74.p.rapidapi.com")
#             headers = {
#                 "x-rapidapi-key": self.api_key,
#                 "x-rapidapi-host": "google-search74.p.rapidapi.com"
#             }
            
#             encoded_query = urllib.parse.quote(query)
#             conn.request("GET", f"/?query={encoded_query}&limit={max_results*2}", headers=headers)
#             res = conn.getresponse()
            
#             if res.status != 200:
#                 print(f"Google search failed: {res.status}")
#                 return []
            
#             data = json.loads(res.read().decode())
#             profiles = []
            
#             for result in data.get("results", []):
#                 url = result.get("url", "")
#                 if "linkedin.com/in/" in url:
#                     clean_url = url.split("?")[0].rstrip("/")
#                     # Extract basic info from search result
#                     profiles.append({
#                         "url": clean_url,
#                         "title": result.get("title", ""),
#                         "snippet": result.get("description", "")
#                     })
            
#             # Deduplicate by URL and limit
#             seen = set()
#             unique_profiles = []
#             for p in profiles:
#                 if p["url"] not in seen:
#                     seen.add(p["url"])
#                     unique_profiles.append(p)
            
#             unique_profiles = unique_profiles[:max_results]
#             self.search_cache[query] = unique_profiles
#             print(f"Found {len(unique_profiles)} LinkedIn profile URLs")
#             return unique_profiles
            
#         except Exception as e:
#             print(f"Search error: {e}")
#             return []
    
#     def enrich_profile(self, linkedin_url):
#         """Get detailed profile data from LinkedIn URL"""
#         if linkedin_url in self.profile_cache:
#             print(f"Using cached profile for: {linkedin_url}")
#             return self.profile_cache[linkedin_url]
        
#         # Try multiple URL formats
#         url_variants = [
#             linkedin_url,
#             linkedin_url.rstrip('/'),
#             linkedin_url + '/' if not linkedin_url.endswith('/') else linkedin_url[:-1]
#         ]
        
#         # Use the correct endpoint (enrich-lead works, get-linkedin-profile doesn't exist)
#         endpoints_to_try = [
#             "/enrich-lead"
#         ]
        
#         for endpoint_base in endpoints_to_try:
#             for url_variant in url_variants:
#                 try:
#                     conn = http.client.HTTPSConnection("fresh-linkedin-profile-data.p.rapidapi.com")
#                     headers = {
#                         "x-rapidapi-key": self.api_key,
#                         "x-rapidapi-host": "fresh-linkedin-profile-data.p.rapidapi.com"
#                     }
                    
#                     encoded_url = urllib.parse.quote(url_variant, safe='')
#                     endpoint = (
#                         f"{endpoint_base}?linkedin_url={encoded_url}"
#                         "&include_skills=true"
#                         "&include_certifications=true"
#                         "&include_publications=false"
#                         "&include_honors=false"
#                         "&include_volunteers=false"
#                         "&include_projects=false"
#                         "&include_patents=false"
#                         "&include_courses=false"
#                         "&include_organizations=false"
#                         "&include_profile_status=false"
#                         "&include_company_public_url=true"
#                     )
                    
#                     conn.request("GET", endpoint, headers=headers)
#                     res = conn.getresponse()
                    
#                     if res.status == 200:
#                         response_data = json.loads(res.read().decode())
                        
#                         # Data is nested under 'data' key
#                         data = response_data.get('data', {})
                        
#                         if not data:
#                             print(f"⚠️  Empty data returned for {linkedin_url}")
#                             continue
                        
#                         # Extract profile information using the correct field names
#                         profile = {
#                             "name": data.get("full_name", "Unknown"),
#                             "first_name": data.get("first_name", ""),
#                             "last_name": data.get("last_name", ""),
#                             "headline": data.get("headline", ""),
#                             "location": data.get("location", ""),
#                             "city": data.get("city", ""),
#                             "state": data.get("state", ""),
#                             "country": data.get("country", ""),
#                             "about": data.get("about", ""),
#                             "company": data.get("company", ""),
#                             "job_title": data.get("job_title", ""),
#                             "experiences": data.get("experiences", []),
#                             "educations": data.get("educations", []),
#                             # Fix skills - if it's a string, split it; if list, keep as is
#                             "skills": self._parse_skills(data.get("skills", [])),
#                             "languages": data.get("languages", []),
#                             "connection_count": data.get("connection_count", 0),
#                             "follower_count": data.get("follower_count", 0),
#                             "profile_image_url": data.get("profile_image_url", ""),
#                             "linkedin_url": linkedin_url,
#                             "public_id": data.get("public_id", ""),
#                             "is_premium": data.get("is_premium", False),
#                             "is_verified": data.get("is_verified", False),
#                             "company_info": {
#                                 "company": data.get("company", ""),
#                                 "company_linkedin_url": data.get("company_linkedin_url", ""),
#                                 "company_logo_url": data.get("company_logo_url", ""),
#                                 "company_industry": data.get("company_industry", ""),
#                                 "company_employee_count": data.get("company_employee_count", 0),
#                             }
#                         }
                        
#                         self.profile_cache[linkedin_url] = profile
#                         print(f"✅ Enriched: {profile['name']} - {profile['headline'][:50]}")
#                         return profile
#                     elif res.status != 404:
#                         # Log non-404 errors for debugging
#                         error_data = res.read().decode()
#                         print(f"Non-404 error for {linkedin_url}: {res.status} - {error_data[:100]}")
                        
#                 except Exception as e:
#                     # Continue trying other variants
#                     continue
        
#         # All attempts failed
#         print(f"❌ All enrichment attempts failed for {linkedin_url}")
#         return None
    
#     def run(self, job_info):
#         """Main search workflow: find URLs then enrich them"""
#         if not job_info or not job_info.get("title"):
#             print("Warning: No job title provided, cannot search")
#             return []
        
#         query = self.build_search_query(job_info)
#         print(f"Search query: {query}")
        
#         # Step 1: Find LinkedIn profiles (with basic info from search results)
#         search_results = self.search_linkedin_profiles(query, max_results=20)  # Get more to filter
        
#         if not search_results:
#             print("No LinkedIn profiles found")
#             return []
        
#         # Step 2: Try to enrich profiles, fall back to search result data if enrichment fails
#         all_profiles = []
#         enrichment_success_count = 0
        
#         for result in search_results:
#             url = result["url"]
#             enriched_profile = self.enrich_profile(url)
            
#             if enriched_profile:
#                 all_profiles.append(enriched_profile)
#                 enrichment_success_count += 1
#             else:
#                 # Fallback: create basic profile from search result
#                 print(f"⚠️  Using fallback data for {url}")
#                 basic_profile = {
#                     "name": self._extract_name_from_title(result.get("title", "")),
#                     "headline": result.get("snippet", "")[:200],
#                     "location": "",
#                     "skills": [],
#                     "educations": [],
#                     "experiences": [],
#                     "certifications": [],
#                     "linkedin_url": url,
#                     "about": result.get("snippet", ""),
#                     "data_source": "search_fallback"
#                 }
#                 all_profiles.append(basic_profile)
        
#         # Step 3: Score candidates using comprehensive rubric
#         print(f"\n📊 Scoring {len(all_profiles)} candidates using rubric...")
#         scored_candidates = []
        
#         for candidate in all_profiles:
#             # Get comprehensive score
#             score_result = self.scorer.score_candidate(candidate, job_info)
            
#             # Add scoring info to candidate
#             candidate["_score"] = score_result["total_score"]
#             candidate["_grade"] = score_result["grade"]
#             candidate["_score_breakdown"] = score_result["breakdown"]
#             candidate["_score_reasons"] = score_result["reasons"]
            
#             scored_candidates.append(candidate)
        
#         # Sort by score (highest first)
#         scored_candidates.sort(key=lambda x: x.get("_score", 0), reverse=True)
        
#         # Filter: only keep candidates with score >= 35 (grade C or better)
#         filtered_candidates = [c for c in scored_candidates if c.get("_score", 0) >= 35]
        
#         print(f"\n📊 Scoring Results:")
#         print(f"   • Total profiles scored: {len(all_profiles)}")
#         print(f"   • Passed threshold (≥35): {len(filtered_candidates)}")
#         print(f"   • Enrichment success: {enrichment_success_count}/{len(search_results)}")
        
#         if filtered_candidates:
#             print(f"\n   🏆 Top 5 Matches:")
#             for i, c in enumerate(filtered_candidates[:5], 1):
#                 print(f"   {i}. {c['name']:<30} | Score: {c['_score']:.1f}/100 | {c['_grade']}")
        
#         return filtered_candidates
    
#     def _filter_candidates(self, candidates, job_info):
#         """Filter candidates based on job requirements"""
#         experience_level = job_info.get("experience_level", "").lower()
#         required_skills = [s.lower() for s in job_info.get("required_skills", [])]
        
#         filtered = []
        
#         for candidate in candidates:
#             score = 0
#             reasons = []
            
#             # Check experience level
#             if experience_level in ["entry", "intern"]:
#                 # For interns/entry-level, prefer recent graduates or current students
#                 if self._is_recent_graduate_or_student(candidate):
#                     score += 3
#                     reasons.append("Recent grad/student")
                
#                 # Penalize if they have extensive senior experience
#                 if self._has_senior_experience(candidate):
#                     score -= 2
#                     reasons.append("Senior experience (may be overqualified)")
            
#             # Check skills match
#             candidate_skills_text = self._get_candidate_skills_text(candidate).lower()
#             matching_skills = [s for s in required_skills if s in candidate_skills_text]
            
#             if matching_skills:
#                 score += len(matching_skills)
#                 reasons.append(f"Matches {len(matching_skills)} required skills")
            
#             # Check headline/title relevance
#             headline = candidate.get("headline", "").lower()
#             title = job_info.get("title", "").lower()
            
#             # For interns, check if headline mentions student/intern/seeking
#             if experience_level in ["entry", "intern"]:
#                 intern_keywords = ["intern", "student", "graduate", "seeking", "looking for"]
#                 if any(kw in headline for kw in intern_keywords):
#                     score += 2
#                     reasons.append("Seeking opportunities")
            
#             # Check title match
#             title_keywords = title.split()[:3]  # First 3 words of job title
#             if any(kw in headline for kw in title_keywords if len(kw) > 3):
#                 score += 1
#                 reasons.append("Title match")
            
#             # Add candidate with score
#             if score > 0:  # Only include if any positive match
#                 candidate["_match_score"] = score
#                 candidate["_match_reasons"] = reasons
#                 filtered.append(candidate)
        
#         # Sort by score (highest first)
#         filtered.sort(key=lambda x: x.get("_match_score", 0), reverse=True)
        
#         # Print filtering results
#         print(f"\n   Top matches:")
#         for i, c in enumerate(filtered[:5], 1):
#             print(f"   {i}. {c['name']} (score: {c['_match_score']}) - {', '.join(c['_match_reasons'])}")
        
#         return filtered
    
#     def _is_recent_graduate_or_student(self, candidate):
#         """Check if candidate is a recent graduate or current student"""
#         educations = candidate.get("educations", [])
#         current_year = 2025
        
#         for edu in educations:
#             # Check if currently studying (no end year or recent end year)
#             end_year = edu.get("end_year")
#             degree = edu.get("degree", "").lower()
            
#             # Current student (no end year but has start year)
#             if not end_year and edu.get("start_year"):
#                 return True
            
#             # Recent graduate (graduated in last 3 years)
#             if end_year and isinstance(end_year, int):
#                 if current_year - end_year <= 3:
#                     return True
            
#             # Bachelor's degree is a good signal for entry-level
#             if "bachelor" in degree or "b.s" in degree or "b.a" in degree:
#                 if not end_year or (end_year and current_year - end_year <= 3):
#                     return True
        
#         return False
    
#     def _has_senior_experience(self, candidate):
#         """Check if candidate has senior-level experience"""
#         experiences = candidate.get("experiences", [])
#         headline = candidate.get("headline", "").lower()
        
#         # Check headline for senior keywords
#         senior_keywords = ["director", "vp", "head of", "senior", "lead", "principal", "chief"]
#         if any(kw in headline for kw in senior_keywords):
#             return True
        
#         # Check experience duration and titles
#         total_years = 0
#         for exp in experiences:
#             title = exp.get("title", "").lower()
            
#             # Senior titles
#             if any(kw in title for kw in senior_keywords):
#                 return True
            
#             # Parse duration
#             duration_str = exp.get("duration", "")
#             if "yr" in duration_str:
#                 try:
#                     years = int(duration_str.split("yr")[0].strip().split()[-1])
#                     total_years += years
#                 except:
#                     pass
        
#         # If total experience is more than 8 years, likely senior
#         if total_years > 8:
#             return True
        
#         return False
    
#     def _get_candidate_skills_text(self, candidate):
#         """Get all skills-related text for matching"""
#         text_parts = []
        
#         # Skills list
#         skills = candidate.get("skills", [])
#         if skills:
#             text_parts.extend(skills)
        
#         # Headline
#         headline = candidate.get("headline", "")
#         if headline:
#             text_parts.append(headline)
        
#         # About section
#         about = candidate.get("about", "")
#         if about:
#             text_parts.append(about)
        
#         # Recent experience descriptions
#         experiences = candidate.get("experiences", [])[:2]
#         for exp in experiences:
#             if exp.get("description"):
#                 text_parts.append(exp["description"])
#             if exp.get("skills"):
#                 text_parts.append(exp["skills"])
        
#         return " ".join(text_parts)
    
#     def _extract_name_from_title(self, title):
#         """Extract name from Google search result title"""
#         # Titles are usually like: "Name - Position - Company | LinkedIn"
#         if " - " in title:
#             return title.split(" - ")[0].strip()
#         elif " | " in title:
#             return title.split(" | ")[0].strip()
#         return title.strip()
    
#     def _parse_skills(self, skills_data):
#         """Parse skills data which might be string or list"""
#         if isinstance(skills_data, list):
#             # If it's already a list, return it
#             return skills_data
#         elif isinstance(skills_data, str):
#             # If it's a string, try to parse it intelligently
#             if '|' in skills_data:
#                 return [s.strip() for s in skills_data.split('|')]
#             elif ',' in skills_data and len(skills_data) > 50:
#                 # Likely comma-separated
#                 return [s.strip() for s in skills_data.split(',')]
#             else:
#                 # Single skill or unparseable
#                 return [skills_data] if skills_data else []
#         return []


# class RecruiterAgent:
#     """Main recruiting agent that orchestrates the candidate search process"""
#     def __init__(self, preferences=None):
#         self.cache = RedisCache(ttl=1800)
        
#         # Set up preferences (both filters disabled by default)
#         self.preferences = preferences or SearchPreferences(
#             prefer_elite_schools=False,
#             use_location_filter=False
#         )
        
#         # Initialize tools
#         self.tools = type("Tools", (), {})()
#         self.tools.parser = JobParser()
#         self.tools.search = LinkedInSearchTool(RAPIDAPI_KEY, self.preferences)
#         self.tools.scorer = CandidateScorer()  # Add scorer
#         self.tools.scraper = None  # Future: additional scraping if needed
#         self.tools.outreach = None # Future: automated outreach
        
#         # Initialize brain and router
#         self.brain = RecruiterBrain(get_gemini_model())
#         self.router = ActionRouter(self.tools)

#     def run(self, job_request):
#         """
#         Main agent logic: parse job and find candidates
        
#         Args:
#             job_request: Dict with 'description' key containing job description text
            
#         Returns:
#             Dict with job info and candidate list
#         """
#         state = AgentState(job_request)

#         while not state.done:
#             # Brain decides next action
#             decision = self.brain.decide(state)
            
#             # Router executes the action
#             self.router.execute(decision, state)
            
#             # Update metrics
#             state.update_metrics()
            
#             # Check termination conditions
#             if decision["action"] == "stop":
#                 state.done = True
#             # Safety limit: prevent infinite loops
#             elif len(state.actions_taken) > 20:
#                 print("Warning: Reached action limit (20), stopping")
#                 state.done = True

#         return state.finalize()

# v4 

# Core agent functionality
from agent.state import AgentState
from agent.brain import RecruiterBrain
from agent.router import ActionRouter
from agent.scorer import CandidateScorer
from infra.cache import RedisCache
import json
import os
import requests
import http.client
import urllib.parse
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")

# Default elite schools list (user can override)
ELITE_SCHOOLS = [
    "MIT", "Stanford", "Harvard", "Carnegie Mellon", "UC Berkeley",
    "Caltech", "Princeton", "Yale", "Columbia", "Cornell"
]


class GeminiModel:
    """Direct REST API wrapper for Gemini"""
    def __init__(self, model_name="gemini-1.5-flash"):
        self.model_name = model_name
        self.api_key = GEMINI_API_KEY
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"
    
    def generate_content(self, prompt):
        """Generate content using direct REST API call"""
        url = f"{self.base_url}/{self.model_name}:generateContent"
        
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key
        }
        
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }]
        }
        
        response = requests.post(url, json=payload, headers=headers)
        
        if response.status_code != 200:
            raise Exception(f"Gemini API error: {response.status_code} - {response.text}")
        
        data = response.json()
        
        if "candidates" in data and len(data["candidates"]) > 0:
            candidate = data["candidates"][0]
            if "content" in candidate and "parts" in candidate["content"]:
                text = "".join(part.get("text", "") for part in candidate["content"]["parts"])
                return type("Response", (), {"text": text})()
        
        raise Exception(f"Unexpected API response format: {data}")


def get_gemini_model(model_name=None):
    """Get a Gemini model using direct REST API"""
    if model_name is None:
        model_name = os.getenv("GEMINI_MODEL_NAME", "gemini-1.5-flash")
    return GeminiModel(model_name)


class SearchPreferences:
    """
    User-configurable search preferences
    
    These preferences control SEARCH FILTERING only:
    - prefer_elite_schools: Filter search results by elite schools
    - use_location_filter: Filter search results by preferred locations
    
    Note: If filters are disabled (default), scoring still happens based on job requirements
    """
    def __init__(self, prefer_elite_schools=False, elite_schools=None, 
                 use_location_filter=False, preferred_locations=None):
        # Elite school filter
        self.prefer_elite_schools = prefer_elite_schools
        self.elite_schools = elite_schools if (prefer_elite_schools and elite_schools) else []
        
        # Location filter (optional, default disabled)
        self.use_location_filter = use_location_filter
        self.preferred_locations = [loc for loc in (preferred_locations or []) if loc and loc.strip()] if use_location_filter else []


class JobParser:
    """Uses Gemini to parse and extract job info"""
    def __init__(self):
        self.model = get_gemini_model()

    def parse(self, job_description):
        prompt = (
            "Parse the following job description into JSON with these keys: "
            "title (string), required_skills (array), preferred_skills (array), "
            "experience_level (string: entry/mid/senior), locations (array), "
            "key_responsibilities (array). Only return valid JSON with no markdown formatting.\n\n"
            f"{job_description}"
        )
        
        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0]
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0]
            
            # Parse JSON
            job_info = json.loads(response_text.strip())
            
            # Ensure required keys exist
            job_info.setdefault("title", "")
            job_info.setdefault("required_skills", [])
            job_info.setdefault("preferred_skills", [])
            job_info.setdefault("experience_level", "")
            job_info.setdefault("locations", [])
            job_info.setdefault("key_responsibilities", [])
            
            return job_info
        except Exception as e:
            print(f"Error parsing job description: {e}")
            return {
                "title": "",
                "required_skills": [],
                "preferred_skills": [],
                "experience_level": "",
                "locations": [],
                "key_responsibilities": []
            }


class LinkedInSearchTool:
    """Search and enrich LinkedIn profiles"""
    def __init__(self, api_key, preferences=None):
        self.api_key = api_key
        self.preferences = preferences or SearchPreferences()
        self.search_cache = {}
        self.profile_cache = {}
        
    def build_search_query(self, job_info):
        """Build search query based on job requirements"""
        query_parts = ["site:linkedin.com/in"]
        
        # Required: Job title/role - be more specific for entry-level positions
        title = job_info.get("title", "")
        experience_level = job_info.get("experience_level", "").lower()
        
        if title:
            # For internships/entry-level, add specific keywords
            if "intern" in title.lower() or experience_level == "entry":
                query_parts.append(f'("{title}" OR "student" OR "graduate" OR "seeking internship")')
            else:
                query_parts.append(f'"{title}"')
        
        # Optional: Skills (pick top 2 required skills) - be more selective
        skills = job_info.get("required_skills", [])[:2]
        if skills:
            # Only use shorter, more specific skills
            filtered_skills = [s for s in skills if len(s) < 30][:2]
            if filtered_skills:
                skills_part = " OR ".join(f'"{s}"' for s in filtered_skills)
                query_parts.append(f"({skills_part})")
        
        # Optional: Location filter (ONLY if explicitly enabled in preferences)
        if self.preferences.use_location_filter and self.preferences.preferred_locations:
            valid_locations = [loc for loc in self.preferences.preferred_locations if loc and loc.strip()]
            if valid_locations:
                locations = valid_locations[:2]
                loc_part = " OR ".join(f'"{loc}"' for loc in locations)
                query_parts.append(f"({loc_part})")
        
        # Optional: Elite schools (ONLY if explicitly enabled in preferences)
        if self.preferences.prefer_elite_schools and self.preferences.elite_schools:
            valid_schools = [s for s in self.preferences.elite_schools if s and s.strip()]
            if valid_schools:
                schools = valid_schools[:3]
                school_part = " OR ".join(f'"{s}"' for s in schools)
                query_parts.append(f"({school_part})")
        
        return " ".join(query_parts)
    
    def search_linkedin_profiles(self, query, max_results=10):
        """Search using Google API for LinkedIn profiles"""
        if query in self.search_cache:
            print(f"Using cached search results for: {query}")
            return self.search_cache[query]
        
        try:
            conn = http.client.HTTPSConnection("google-search74.p.rapidapi.com")
            headers = {
                "x-rapidapi-key": self.api_key,
                "x-rapidapi-host": "google-search74.p.rapidapi.com"
            }
            
            encoded_query = urllib.parse.quote(query)
            conn.request("GET", f"/?query={encoded_query}&limit={max_results*2}", headers=headers)
            res = conn.getresponse()
            
            if res.status != 200:
                print(f"Google search failed: {res.status}")
                return []
            
            data = json.loads(res.read().decode())
            profiles = []
            
            for result in data.get("results", []):
                url = result.get("url", "")
                if "linkedin.com/in/" in url:
                    clean_url = url.split("?")[0].rstrip("/")
                    # Extract basic info from search result
                    profiles.append({
                        "url": clean_url,
                        "title": result.get("title", ""),
                        "snippet": result.get("description", "")
                    })
            
            # Deduplicate by URL and limit
            seen = set()
            unique_profiles = []
            for p in profiles:
                if p["url"] not in seen:
                    seen.add(p["url"])
                    unique_profiles.append(p)
            
            unique_profiles = unique_profiles[:max_results]
            self.search_cache[query] = unique_profiles
            print(f"Found {len(unique_profiles)} LinkedIn profile URLs")
            return unique_profiles
            
        except Exception as e:
            print(f"Search error: {e}")
            return []
    
    def enrich_profile(self, linkedin_url):
        """Get detailed profile data from LinkedIn URL"""
        if linkedin_url in self.profile_cache:
            print(f"Using cached profile for: {linkedin_url}")
            return self.profile_cache[linkedin_url]
        
        # Try multiple URL formats
        url_variants = [
            linkedin_url,
            linkedin_url.rstrip('/'),
            linkedin_url + '/' if not linkedin_url.endswith('/') else linkedin_url[:-1]
        ]
        
        # Use the correct endpoint (enrich-lead works, get-linkedin-profile doesn't exist)
        endpoints_to_try = [
            "/enrich-lead"
        ]
        
        for endpoint_base in endpoints_to_try:
            for url_variant in url_variants:
                try:
                    conn = http.client.HTTPSConnection("fresh-linkedin-profile-data.p.rapidapi.com")
                    headers = {
                        "x-rapidapi-key": self.api_key,
                        "x-rapidapi-host": "fresh-linkedin-profile-data.p.rapidapi.com"
                    }
                    
                    encoded_url = urllib.parse.quote(url_variant, safe='')
                    endpoint = (
                        f"{endpoint_base}?linkedin_url={encoded_url}"
                        "&include_skills=true"
                        "&include_certifications=true"
                        "&include_publications=false"
                        "&include_honors=false"
                        "&include_volunteers=false"
                        "&include_projects=false"
                        "&include_patents=false"
                        "&include_courses=false"
                        "&include_organizations=false"
                        "&include_profile_status=false"
                        "&include_company_public_url=true"
                    )
                    
                    conn.request("GET", endpoint, headers=headers)
                    res = conn.getresponse()
                    
                    if res.status == 200:
                        response_data = json.loads(res.read().decode())
                        
                        # Data is nested under 'data' key
                        data = response_data.get('data', {})
                        
                        if not data:
                            print(f"⚠️  Empty data returned for {linkedin_url}")
                            continue
                        
                        # Extract profile information using the correct field names
                        profile = {
                            "name": data.get("full_name", "Unknown"),
                            "first_name": data.get("first_name", ""),
                            "last_name": data.get("last_name", ""),
                            "headline": data.get("headline", ""),
                            "location": data.get("location", ""),
                            "city": data.get("city", ""),
                            "state": data.get("state", ""),
                            "country": data.get("country", ""),
                            "about": data.get("about", ""),
                            "company": data.get("company", ""),
                            "job_title": data.get("job_title", ""),
                            "experiences": data.get("experiences", []),
                            "educations": data.get("educations", []),
                            # Fix skills - if it's a string, split it; if list, keep as is
                            "skills": self._parse_skills(data.get("skills", [])),
                            "languages": data.get("languages", []),
                            "connection_count": data.get("connection_count", 0),
                            "follower_count": data.get("follower_count", 0),
                            "profile_image_url": data.get("profile_image_url", ""),
                            "linkedin_url": linkedin_url,
                            "public_id": data.get("public_id", ""),
                            "is_premium": data.get("is_premium", False),
                            "is_verified": data.get("is_verified", False),
                            "company_info": {
                                "company": data.get("company", ""),
                                "company_linkedin_url": data.get("company_linkedin_url", ""),
                                "company_logo_url": data.get("company_logo_url", ""),
                                "company_industry": data.get("company_industry", ""),
                                "company_employee_count": data.get("company_employee_count", 0),
                            }
                        }
                        
                        self.profile_cache[linkedin_url] = profile
                        print(f"✅ Enriched: {profile['name']} - {profile['headline'][:50]}")
                        return profile
                    elif res.status != 404:
                        # Log non-404 errors for debugging
                        error_data = res.read().decode()
                        print(f"Non-404 error for {linkedin_url}: {res.status} - {error_data[:100]}")
                        
                except Exception as e:
                    # Continue trying other variants
                    continue
        
        # All attempts failed
        print(f"❌ All enrichment attempts failed for {linkedin_url}")
        return None
    
    def run(self, job_info):
        """Main search workflow: find URLs then enrich them"""
        if not job_info or not job_info.get("title"):
            print("Warning: No job title provided, cannot search")
            return []
        
        query = self.build_search_query(job_info)
        print(f"Search query: {query}")
        
        # Step 1: Find LinkedIn profiles (with basic info from search results)
        search_results = self.search_linkedin_profiles(query, max_results=20)  # Get more to filter
        
        if not search_results:
            print("No LinkedIn profiles found")
            return []
        
        # Step 2: Enrich profiles (just get the data, don't score yet)
        enriched_profiles = []
        enrichment_success_count = 0
        
        for result in search_results:
            url = result["url"]
            enriched_profile = self.enrich_profile(url)
            
            if enriched_profile:
                enriched_profiles.append(enriched_profile)
                enrichment_success_count += 1
            else:
                # Fallback: create basic profile from search result
                print(f"⚠️  Using fallback data for {url}")
                basic_profile = {
                    "name": self._extract_name_from_title(result.get("title", "")),
                    "headline": result.get("snippet", "")[:200],
                    "location": "",
                    "skills": [],
                    "educations": [],
                    "experiences": [],
                    "certifications": [],
                    "linkedin_url": url,
                    "about": result.get("snippet", ""),
                    "data_source": "search_fallback"
                }
                enriched_profiles.append(basic_profile)
        
        print(f"\n📊 Enrichment Results:")
        print(f"   • Profiles found: {len(search_results)}")
        print(f"   • Successfully enriched: {enrichment_success_count}")
        print(f"   • Using fallback data: {len(search_results) - enrichment_success_count}")
        
        # Return enriched profiles WITHOUT scoring (scoring happens in agent)
        return enriched_profiles
    
    def _filter_candidates(self, candidates, job_info):
        """Filter candidates based on job requirements"""
        experience_level = job_info.get("experience_level", "").lower()
        required_skills = [s.lower() for s in job_info.get("required_skills", [])]
        
        filtered = []
        
        for candidate in candidates:
            score = 0
            reasons = []
            
            # Check experience level
            if experience_level in ["entry", "intern"]:
                # For interns/entry-level, prefer recent graduates or current students
                if self._is_recent_graduate_or_student(candidate):
                    score += 3
                    reasons.append("Recent grad/student")
                
                # Penalize if they have extensive senior experience
                if self._has_senior_experience(candidate):
                    score -= 2
                    reasons.append("Senior experience (may be overqualified)")
            
            # Check skills match
            candidate_skills_text = self._get_candidate_skills_text(candidate).lower()
            matching_skills = [s for s in required_skills if s in candidate_skills_text]
            
            if matching_skills:
                score += len(matching_skills)
                reasons.append(f"Matches {len(matching_skills)} required skills")
            
            # Check headline/title relevance
            headline = candidate.get("headline", "").lower()
            title = job_info.get("title", "").lower()
            
            # For interns, check if headline mentions student/intern/seeking
            if experience_level in ["entry", "intern"]:
                intern_keywords = ["intern", "student", "graduate", "seeking", "looking for"]
                if any(kw in headline for kw in intern_keywords):
                    score += 2
                    reasons.append("Seeking opportunities")
            
            # Check title match
            title_keywords = title.split()[:3]  # First 3 words of job title
            if any(kw in headline for kw in title_keywords if len(kw) > 3):
                score += 1
                reasons.append("Title match")
            
            # Add candidate with score
            if score > 0:  # Only include if any positive match
                candidate["_match_score"] = score
                candidate["_match_reasons"] = reasons
                filtered.append(candidate)
        
        # Sort by score (highest first)
        filtered.sort(key=lambda x: x.get("_match_score", 0), reverse=True)
        
        # Print filtering results
        print(f"\n   Top matches:")
        for i, c in enumerate(filtered[:5], 1):
            print(f"   {i}. {c['name']} (score: {c['_match_score']}) - {', '.join(c['_match_reasons'])}")
        
        return filtered
    
    def _is_recent_graduate_or_student(self, candidate):
        """Check if candidate is a recent graduate or current student"""
        educations = candidate.get("educations", [])
        current_year = 2025
        
        for edu in educations:
            # Check if currently studying (no end year or recent end year)
            end_year = edu.get("end_year")
            degree = edu.get("degree", "").lower()
            
            # Current student (no end year but has start year)
            if not end_year and edu.get("start_year"):
                return True
            
            # Recent graduate (graduated in last 3 years)
            if end_year and isinstance(end_year, int):
                if current_year - end_year <= 3:
                    return True
            
            # Bachelor's degree is a good signal for entry-level
            if "bachelor" in degree or "b.s" in degree or "b.a" in degree:
                if not end_year or (end_year and current_year - end_year <= 3):
                    return True
        
        return False
    
    def _has_senior_experience(self, candidate):
        """Check if candidate has senior-level experience"""
        experiences = candidate.get("experiences", [])
        headline = candidate.get("headline", "").lower()
        
        # Check headline for senior keywords
        senior_keywords = ["director", "vp", "head of", "senior", "lead", "principal", "chief"]
        if any(kw in headline for kw in senior_keywords):
            return True
        
        # Check experience duration and titles
        total_years = 0
        for exp in experiences:
            title = exp.get("title", "").lower()
            
            # Senior titles
            if any(kw in title for kw in senior_keywords):
                return True
            
            # Parse duration
            duration_str = exp.get("duration", "")
            if "yr" in duration_str:
                try:
                    years = int(duration_str.split("yr")[0].strip().split()[-1])
                    total_years += years
                except:
                    pass
        
        # If total experience is more than 8 years, likely senior
        if total_years > 8:
            return True
        
        return False
    
    def _get_candidate_skills_text(self, candidate):
        """Get all skills-related text for matching"""
        text_parts = []
        
        # Skills list
        skills = candidate.get("skills", [])
        if skills:
            text_parts.extend(skills)
        
        # Headline
        headline = candidate.get("headline", "")
        if headline:
            text_parts.append(headline)
        
        # About section
        about = candidate.get("about", "")
        if about:
            text_parts.append(about)
        
        # Recent experience descriptions
        experiences = candidate.get("experiences", [])[:2]
        for exp in experiences:
            if exp.get("description"):
                text_parts.append(exp["description"])
            if exp.get("skills"):
                text_parts.append(exp["skills"])
        
        return " ".join(text_parts)
    
    def _extract_name_from_title(self, title):
        """Extract name from Google search result title"""
        # Titles are usually like: "Name - Position - Company | LinkedIn"
        if " - " in title:
            return title.split(" - ")[0].strip()
        elif " | " in title:
            return title.split(" | ")[0].strip()
        return title.strip()
    
    def _parse_skills(self, skills_data):
        """Parse skills data which might be string or list"""
        if isinstance(skills_data, list):
            # If it's already a list, return it
            return skills_data
        elif isinstance(skills_data, str):
            # If it's a string, try to parse it intelligently
            if '|' in skills_data:
                return [s.strip() for s in skills_data.split('|')]
            elif ',' in skills_data and len(skills_data) > 50:
                # Likely comma-separated
                return [s.strip() for s in skills_data.split(',')]
            else:
                # Single skill or unparseable
                return [skills_data] if skills_data else []
        return []


class RecruiterAgent:
    """Main recruiting agent that orchestrates the candidate search process"""
    def __init__(self, preferences=None):
        self.cache = RedisCache(ttl=1800)
        
        # Set up preferences (both filters disabled by default)
        self.preferences = preferences or SearchPreferences(
            prefer_elite_schools=False,
            use_location_filter=False
        )
        
        # Initialize tools
        self.tools = type("Tools", (), {})()
        self.tools.parser = JobParser()
        self.tools.search = LinkedInSearchTool(RAPIDAPI_KEY, self.preferences)
        self.tools.scorer = CandidateScorer()  # Add scorer
        self.tools.scraper = None  # Future: additional scraping if needed
        self.tools.outreach = None # Future: automated outreach
        
        # Initialize brain and router
        self.brain = RecruiterBrain(get_gemini_model())
        self.router = ActionRouter(self.tools)

    def run(self, job_request):
        """
        Main agent logic: parse job and find candidates
        
        Args:
            job_request: Dict with 'description' key containing job description text
            
        Returns:
            Dict with job info and candidate list
        """
        state = AgentState(job_request)

        while not state.done:
            # Brain decides next action
            decision = self.brain.decide(state)
            
            # Router executes the action
            self.router.execute(decision, state)
            
            # Update metrics
            state.update_metrics()
            
            # Check termination conditions
            if decision["action"] == "stop":
                state.done = True
            # Safety limit: prevent infinite loops
            elif len(state.actions_taken) > 20:
                print("Warning: Reached action limit (20), stopping")
                state.done = True

        return state.finalize()