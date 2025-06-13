# Agent state management
import time
from typing import Dict, List, Any, Optional


class AgentState:
    """Manages the state of the recruiting agent throughout its execution"""
    
    def __init__(self, job_request: Dict[str, Any]):
        # Input
        self.job_request = job_request
        self.job_description = job_request.get("description", "")
        self.job_id = job_request.get("job_id", "")
        
        # Parsed job info
        self.parsed_job: Optional[Dict[str, Any]] = None
        
        # Search results
        self.search_results: List[Dict[str, Any]] = []
        
        # Candidates (enriched profiles)
        self.candidates: List[Dict[str, Any]] = []
        
        # State tracking
        self.actions_taken: List[str] = []
        self.done = False
        self.error: Optional[str] = None
        
        # Metrics
        self.start_time = time.time()
        self.parse_time: Optional[float] = None
        self.search_time: Optional[float] = None
        self.total_time: Optional[float] = None
        
        # Status flags
        self.job_parsed = False
        self.search_attempted = False
        self.search_succeeded = False
    
    def update_metrics(self):
        """Update timing metrics"""
        current_time = time.time()
        self.total_time = current_time - self.start_time
    
    def mark_job_parsed(self, parsed_job: Dict[str, Any]):
        """Mark job as successfully parsed"""
        self.parsed_job = parsed_job
        self.job_parsed = True
        self.parse_time = time.time() - self.start_time
        self.actions_taken.append("parse_job")
    
    def mark_search_attempted(self, success: bool, results: List[Dict[str, Any]] = None):
        """Mark search as attempted"""
        self.search_attempted = True
        self.search_succeeded = success
        if results:
            self.search_results = results
            self.candidates = results
        self.search_time = time.time() - (self.start_time + (self.parse_time or 0))
        self.actions_taken.append("search")
    
    def finalize(self) -> Dict[str, Any]:
        """Finalize and return results"""
        self.update_metrics()
        
        return {
            "job_id": self.job_id,
            "parsed_job": self.parsed_job,
            "candidates": self.candidates,
            "total_candidates": len(self.candidates),
            "actions_taken": self.actions_taken,
            "metrics": {
                "total_time": self.total_time,
                "parse_time": self.parse_time,
                "search_time": self.search_time
            },
            "error": self.error
        }
    
    def set_error(self, error_message: str):
        """Set error state"""
        self.error = error_message
        self.done = True
    
    def get_context(self) -> Dict[str, Any]:
        """Get current context for brain decision making"""
        return {
            "job_parsed": self.job_parsed,
            "search_attempted": self.search_attempted,
            "search_succeeded": self.search_succeeded,
            "num_candidates": len(self.candidates),
            "actions_taken": self.actions_taken,
            "has_error": self.error is not None
        }