# Celery task definitions
from celery import Celery
from agent.core import RecruiterAgent, SearchPreferences
import os
from dotenv import load_dotenv

load_dotenv()

# Configure Celery
celery_app = Celery(
    'recruiting_agent',
    broker=os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0'),
    backend=os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
)

# Celery configuration
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes max
    task_soft_time_limit=240,  # 4 minutes soft limit
)


@celery_app.task(name='api.tasks.run_agent', bind=True)
def run_agent(self, job_request, preferences=None):
    """
    Run the recruiting agent as a Celery task
    
    Args:
        job_request: Dict with 'description' and optional 'job_id'
        preferences: Optional dict with search preferences
            - prefer_elite_schools: bool (default: False)
            - elite_schools: list of school names
            - use_location_filter: bool (default: False)
            - preferred_locations: list of locations
            
    Returns:
        Dict with job info, candidates, and metrics
    """
    try:
        # Create preferences if provided
        search_prefs = None
        if preferences:
            search_prefs = SearchPreferences(
                prefer_elite_schools=preferences.get('prefer_elite_schools', False),
                elite_schools=preferences.get('elite_schools'),
                use_location_filter=preferences.get('use_location_filter', False),
                preferred_locations=preferences.get('preferred_locations')
            )
        
        # Initialize and run agent
        agent = RecruiterAgent(preferences=search_prefs)
        result = agent.run(job_request)
        
        # Update task state with progress
        self.update_state(
            state='SUCCESS',
            meta={
                'current': 100,
                'total': 100,
                'status': f'Found {result.get("total_candidates", 0)} candidates'
            }
        )
        
        return result
        
    except Exception as e:
        # Log error and return structured error response
        error_msg = str(e)
        print(f"Error in run_agent task: {error_msg}")
        
        import traceback
        traceback.print_exc()
        
        return {
            'error': error_msg,
            'job_id': job_request.get('job_id', ''),
            'candidates': [],
            'parsed_job': None,
            'metrics': None
        }


@celery_app.task(name='api.tasks.test_connection')
def test_connection():
    """Simple test task to verify Celery is working"""
    return {
        'status': 'success',
        'message': 'Celery is working correctly'
    }


@celery_app.task(name='api.tasks.parse_job_only')
def parse_job_only(job_description):
    """
    Parse a job description without searching for candidates
    Useful for testing or previewing job requirements
    """
    try:
        from agent.core import JobParser
        parser = JobParser()
        parsed = parser.parse(job_description)
        return {
            'status': 'success',
            'parsed_job': parsed
        }
    except Exception as e:
        return {
            'status': 'error',
            'error': str(e)
        }