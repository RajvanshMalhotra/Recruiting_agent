# Test script for recruiting agent
from agent.core import RecruiterAgent, SearchPreferences
import json


def test_basic_search():
    """Test basic agent functionality"""
    
    # Sample job description
    job_description = """
    Snap Inc is a technology company. We believe the camera presents the greatest opportunity to improve the way people live and communicate. Snap contributes to human progress by empowering people to express themselves, live in the moment, learn about the world, and have fun together. The Company’s three core products are Snapchat, a visual messaging app that enhances your relationships with friends, family, and the world; Lens Studio, an augmented reality platform that powers AR across Snapchat and other services; and it's AR glasses, Spectacles.

Snapchat is a camera and messaging app that connects people to their friends and the world. Every day around the globe, millions of people use Snapchat to communicate with friends, build relationships, play, and learn. No matter where you are or how you express yourself, it’s always the fastest way to share a moment!

We are looking for Machine Learning Engineer Interns to join us for a 13-week Internship Program at Snap Inc!

What you’ll do:

Create models which help drive value for users, advertisers, and our company
Evaluate the technical tradeoffs of every decision
Perform code reviews and ensure exceptional code quality
Build robust, lasting, and scalable products Iterate quickly without compromising quality

Knowledge, Skills & Abilities:

Strong understanding of machine learning approaches and algorithms
Able to prioritize duties and work well on your own
Ability to work with both internal and external partners
Skilled at solving open ambiguous problems
Strong collaboration and mentorship skills

Minimum Qualifications:

Currently enrolled in a Bachelor’s or Master’s program in a technical field such as Computer Science
Graduating between December 2026 and Spring 2027
Must be able to start in office for a 13-week internship that starts in May or June 2026
Machine learning internship, project, academic experience

Preferred Qualifications:

Internship or academic experience working on challenging and innovative computer science projects
Experience working with machine learning frameworks such as TensorFlow, Caffe2, PyTorch, Spark ML, scikit-learn, or related frameworks
Experience working with machine learning, ranking infrastructures, and system design
Experience with mobile apps and/or databases
A passion for Snapchat and creativity!
    """
    
    # Create agent with preferences
    preferences = SearchPreferences(
        prefer_elite_schools=False,  # Don't filter by school
        preferred_locations=["San Francisco", "Remote"]
    )
    
    agent = RecruiterAgent(preferences=preferences)
    
    # Run agent
    print("Starting agent...")
    result = agent.run({
        "description": job_description,
        "job_id": "test_job_123"
    })
    
    # Print results
    print("\n" + "="*60)
    print("RESULTS")
    print("="*60)
    print(f"\nJob ID: {result['job_id']}")
    print(f"\nParsed Job:")
    print(json.dumps(result['parsed_job'], indent=2))
    print(f"\nTotal Candidates Found: {result['total_candidates']}")
    
    if result['candidates']:
        print("\n" + "="*70)
        print("TOP CANDIDATES (Scored by Comprehensive Rubric)")
        print("="*70)
        
        for i, candidate in enumerate(result['candidates'][:5], 1):
            score = candidate.get('_score', 0)
            grade = candidate.get('_grade', 'N/A')
            breakdown = candidate.get('_score_breakdown', {})
            reasons = candidate.get('_score_reasons', [])
            
            print(f"\n{'='*70}")
            print(f"#{i} | {candidate.get('name', 'Unknown')}")
            print(f"{'='*70}")
            print(f"📊 Overall Score: {score:.1f}/100 | Grade: {grade}")
            
            # Show score breakdown
            if breakdown:
                print(f"\n   Score Breakdown:")
                print(f"   ├─ Experience Level: {breakdown.get('experience_level', 0):.1f}/20")
                print(f"   ├─ Skills Match:     {breakdown.get('skills', 0):.1f}/30")
                print(f"   ├─ Education:        {breakdown.get('education', 0):.1f}/20")
                print(f"   ├─ Recency:          {breakdown.get('recency', 0):.1f}/15")
                print(f"   ├─ Location:         {breakdown.get('location', 0):.1f}/10")
                print(f"   └─ Domain:           {breakdown.get('domain', 0):.1f}/5")
            
            # Show reasons
            if reasons:
                print(f"\n   Why This Score:")
                for reason in reasons[:6]:  # Show top 6 reasons
                    print(f"   • {reason}")
            
            print(f"\n   Profile Details:")
            print(f"   ├─ Headline: {candidate.get('headline', 'N/A')[:60]}")
            print(f"   ├─ Location: {candidate.get('location', 'N/A')}")
            print(f"   ├─ Company:  {candidate.get('company', 'N/A')}")
            print(f"   └─ Role:     {candidate.get('job_title', 'N/A')}")
            
            # Education
            educations = candidate.get('educations', [])
            if educations:
                print(f"\n   Education:")
                for edu in educations[:2]:
                    school = edu.get('school', 'N/A')
                    degree = edu.get('degree', 'N/A')
                    field = edu.get('field_of_study', '')
                    end_year = edu.get('end_year', 'Present')
                    
                    if field:
                        print(f"   • {degree} in {field}")
                        print(f"     {school} (Class of {end_year})")
                    else:
                        print(f"   • {degree} - {school} (Class of {end_year})")
            
            # Recent Experience
            experiences = candidate.get('experiences', [])
            if experiences:
                print(f"\n   Recent Experience:")
                for exp in experiences[:2]:
                    title = exp.get('title', 'N/A')
                    company = exp.get('company', 'N/A')
                    duration = exp.get('duration', 'N/A')
                    print(f"   • {title}")
                    print(f"     {company} ({duration})")
            
            # Skills (show first 8)
            skills = candidate.get('skills', [])
            if skills and len(skills) > 0:
                skill_str = ', '.join(str(s) for s in skills[:8] if s)
                if skill_str:
                    print(f"\n   Skills: {skill_str}")
            
            print(f"\n   🔗 LinkedIn: {candidate.get('linkedin_url', 'N/A')}")
            
            # Warn if fallback data
            if candidate.get('data_source') == 'search_fallback':
                print(f"   ⚠️  Limited data (profile enrichment unavailable)")
    
    else:
        print("\n❌ No qualified candidates found matching the requirements")
    
    print(f"\nMetrics:")
    print(json.dumps(result['metrics'], indent=2))
    
    if result['error']:
        print(f"\nError: {result['error']}")


def test_elite_school_filter():
    """Test with elite school preference enabled"""
    
    job_description = """
    Senior ML Research Scientist position at AI research lab.
    Looking for PhD-level candidates with publications in top ML conferences.
    """
    
    preferences = SearchPreferences(
        prefer_elite_schools=True,  # Filter by elite schools
        elite_schools=["MIT", "Stanford", "CMU", "Berkeley"],
        preferred_locations=["Boston", "San Francisco", "New York"]
    )
    
    agent = RecruiterAgent(preferences=preferences)
    
    print("\nTesting with elite school filter...")
    result = agent.run({
        "description": job_description,
        "job_id": "test_elite_job"
    })
    
    print(f"\nFound {result['total_candidates']} candidates from elite schools")


def test_celery_task():
    """Test Celery task integration"""
    from api.tasks import run_agent
    
    job_request = {
        "description": "Looking for a Python developer with Django experience",
        "job_id": "celery_test_job"
    }
    
    preferences = {
        "prefer_elite_schools": False,
        "preferred_locations": ["Remote", "San Francisco"]
    }
    
    print("\nSubmitting Celery task...")
    task = run_agent.delay(job_request, preferences)
    
    print(f"Task ID: {task.id}")
    print("Waiting for result...")
    
    result = task.get(timeout=120)
    print(f"\nTask completed! Found {result['total_candidates']} candidates")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "celery":
        test_celery_task()
    elif len(sys.argv) > 1 and sys.argv[1] == "elite":
        test_elite_school_filter()
    else:
        test_basic_search()