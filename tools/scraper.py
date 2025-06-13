# Scraper tool

import json
import http.client
import urllib.parse
import logging
from infra.cache import RedisCache
from tools.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)

RAPIDAPI_HOST = "fresh-linkedin-profile-data.p.rapidapi.com"

class ProfileScraper:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.cache = RedisCache(ttl=604800)  # 7 days
        self.rate_limiter = RateLimiter(min_interval_seconds=1.5)

    def run(self, search_results):
        profiles = []
        for item in search_results:
            profile = self.scrape(item["url"])
            if profile:
                profiles.append(profile)
        return profiles

    def scrape(self, url: str):
        cache_key = f"profile:{url}"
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

            encoded_url = urllib.parse.quote(url, safe="")
            endpoint = (
                f"/get-linkedin-profile?"
                f"linkedin_url={encoded_url}"
                f"&include_skills=true"
            )

            conn.request("GET", endpoint, headers=headers)
            res = conn.getresponse()

            if res.status != 200:
                logger.error(f"Profile scrape failed {res.status} for {url}")
                return {}

            data = json.loads(res.read().decode())
            self.cache.set(cache_key, data)
            return data

        except Exception as e:
            logger.exception(f"Profile scraping error for {url}: {e}")
            return {}
