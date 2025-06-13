from tools.parser import JobParser
from tools.search import LinkedInSearchTool
from tools.scraper import ProfileScraper
from tools.scorer import LLMScorer
# from tools.outreach import OutreachGenerator
import os

class ToolsBundle:
    def __init__(self, llm):
        api_key = os.getenv("RAPIDAPI_KEY")

        self.parser = JobParser()
        self.search = LinkedInSearchTool(api_key)
        self.scraper = ProfileScraper(api_key)
        self.scorer = LLMScorer(llm)
        # self.outreach = OutreachGenerator()
