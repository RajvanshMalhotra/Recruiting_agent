"""
Streamlit interface for AI Recruiting Agent
"""
import streamlit as st
from agent.core import RecruiterAgent, SearchPreferences, ELITE_SCHOOLS
import json

# Page config
st.set_page_config(
    page_title="AI Recruiting Agent",
    page_icon="🤖",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .candidate-card {
        border: 1px solid #ddd;
        border-radius: 8px;
        padding: 20px;
        margin: 15px 0;
        background: #f8f9fa;
    }
    .score-badge {
        display: inline-block;
        padding: 5px 12px;
        border-radius: 20px;
        font-weight: bold;
        color: white;
        margin: 5px;
    }
    .grade-a { background: #28a745; }
    .grade-b { background: #17a2b8; }
    .grade-c { background: #ffc107; color: #333; }
    .grade-d { background: #dc3545; }
</style>
""", unsafe_allow_html=True)

# Title
st.title("🤖 AI Recruiting Agent")
st.markdown("Find the best candidates using AI-powered search and intelligent scoring")

# Sidebar - Configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # Search Preferences
    st.subheader("Search Filters")
    
    st.info("💡 Filters are optional. By default, all candidates are searched and scored based on job requirements.")
    
    # Location preference
    use_location_filter = st.checkbox("Filter by Location", value=False, 
                                      help="Limit search to specific locations")
    locations = []
    if use_location_filter:
        location_input = st.text_input(
            "Preferred Locations (comma-separated)",
            placeholder="e.g., San Francisco, New York, Remote"
        )
        if location_input:
            locations = [loc.strip() for loc in location_input.split(",") if loc.strip()]
            st.caption(f"✓ Filtering for: {', '.join(locations)}")
    else:
        st.caption("ℹ️ Searching globally, scoring by job location requirements")
    
    # Elite school preference
    use_school_filter = st.checkbox("Filter by Elite Schools", value=False,
                                    help="Limit search to graduates from specific schools")
    schools = []
    if use_school_filter:
        school_input = st.text_input(
            "Elite Schools (comma-separated)",
            value=", ".join(ELITE_SCHOOLS[:5]),
            help="Default list includes MIT, Stanford, Harvard, etc."
        )
        if school_input:
            schools = [s.strip() for s in school_input.split(",") if s.strip()]
            st.caption(f"✓ Filtering for: {', '.join(schools[:3])}...")
    
    st.divider()
    
    # Advanced settings
    with st.expander("🔧 Advanced Settings"):
        min_score = st.slider(
            "Minimum Score Threshold",
            min_value=0,
            max_value=100,
            value=35,
            help="Only show candidates with score >= this value"
        )
        
        max_results = st.number_input(
            "Maximum Results",
            min_value=5,
            max_value=50,
            value=10,
            help="Maximum number of candidates to return"
        )

# Main content
tab1, tab2 = st.tabs(["🔍 Search", "📊 Results"])

with tab1:
    st.header("Job Description")
    
    # Sample job description
    sample_jd = """Snap Inc is looking for Machine Learning Engineer Interns!

What you'll do:
- Create models which help drive value for users, advertisers, and our company
- Evaluate the technical tradeoffs of every decision
- Perform code reviews and ensure exceptional code quality
- Build robust, lasting, and scalable products
- Iterate quickly without compromising quality

Minimum Qualifications:
- Currently enrolled in a Bachelor's or Master's program in Computer Science
- Graduating between December 2026 and Spring 2027
- Machine learning internship, project, or academic experience

Preferred Qualifications:
- Experience working with TensorFlow, PyTorch, scikit-learn
- Experience with machine learning, ranking infrastructures
- A passion for Snapchat and creativity!"""
    
    job_description = st.text_area(
        "Paste job description here:",
        value=sample_jd,
        height=300,
        help="Paste the full job description including requirements and qualifications"
    )
    
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        search_button = st.button("🚀 Search for Candidates", type="primary", use_container_width=True)
    
    with col2:
        clear_button = st.button("🗑️ Clear", use_container_width=True)
    
    if clear_button:
        st.session_state.clear()
        st.rerun()
    
    # Run search
    if search_button:
        if not job_description.strip():
            st.error("Please enter a job description")
        else:
            with st.spinner("🔍 Searching for candidates... This may take 1-2 minutes..."):
                try:
                    # Create preferences
                    preferences = SearchPreferences(
                        prefer_elite_schools=use_school_filter,
                        elite_schools=schools if use_school_filter else [],
                        use_location_filter=use_location_filter,
                        preferred_locations=locations if use_location_filter else []
                    )
                    
                    # Create agent
                    agent = RecruiterAgent(preferences=preferences)
                    
                    # Run search
                    result = agent.run({
                        "description": job_description,
                        "job_id": "streamlit_job"
                    })
                    
                    # Filter by minimum score
                    filtered_candidates = [
                        c for c in result.get('candidates', [])
                        if c.get('_score', 0) >= min_score
                    ][:max_results]
                    
                    # Store in session state
                    st.session_state.result = result
                    st.session_state.filtered_candidates = filtered_candidates
                    st.session_state.search_completed = True
                    
                    st.success(f"✅ Found {len(filtered_candidates)} qualified candidates!")
                    st.balloons()
                    
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
                    st.exception(e)

with tab2:
    if st.session_state.get('search_completed', False):
        result = st.session_state.get('result', {})
        candidates = st.session_state.get('filtered_candidates', [])
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Found", result.get('total_candidates', 0))
        
        with col2:
            st.metric("Qualified", len(candidates))
        
        with col3:
            avg_score = sum(c.get('_score', 0) for c in candidates) / len(candidates) if candidates else 0
            st.metric("Avg Score", f"{avg_score:.1f}/100")
        
        with col4:
            search_time = result.get('metrics', {}).get('search_time', 0)
            st.metric("Search Time", f"{search_time:.1f}s")
        
        st.divider()
        
        # Parsed Job Info
        with st.expander("📋 Parsed Job Requirements"):
            parsed_job = result.get('parsed_job', {})
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Title:**", parsed_job.get('title', 'N/A'))
                st.write("**Experience Level:**", parsed_job.get('experience_level', 'N/A'))
                
                req_skills = parsed_job.get('required_skills', [])
                if req_skills:
                    st.write("**Required Skills:**")
                    for skill in req_skills[:5]:
                        st.write(f"- {skill}")
            
            with col2:
                pref_skills = parsed_job.get('preferred_skills', [])
                if pref_skills:
                    st.write("**Preferred Skills:**")
                    for skill in pref_skills[:5]:
                        st.write(f"- {skill}")
        
        st.divider()
        
        # Candidates
        if candidates:
            st.header(f"🏆 Top {len(candidates)} Candidates")
            
            for i, candidate in enumerate(candidates, 1):
                score = candidate.get('_score', 0)
                grade = candidate.get('_grade', 'N/A')
                breakdown = candidate.get('_score_breakdown', {})
                reasons = candidate.get('_score_reasons', [])
                
                # Determine grade class
                if score >= 75:
                    grade_class = "grade-a"
                elif score >= 55:
                    grade_class = "grade-b"
                elif score >= 35:
                    grade_class = "grade-c"
                else:
                    grade_class = "grade-d"
                
                # Candidate card
                with st.container():
                    st.markdown(f"""
                    <div class="candidate-card">
                        <h3>#{i} {candidate.get('name', 'Unknown')}</h3>
                        <span class="score-badge {grade_class}">{score:.1f}/100 - {grade}</span>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Details in columns
                    col1, col2 = st.columns([2, 1])
                    
                    with col1:
                        st.write("**Headline:**", candidate.get('headline', 'N/A'))
                        st.write("**Location:**", candidate.get('location', 'N/A'))
                        st.write("**Current Role:**", candidate.get('job_title', 'N/A'))
                        st.write("**Company:**", candidate.get('company', 'N/A'))
                        
                        # Education
                        educations = candidate.get('educations', [])
                        if educations:
                            st.write("**Education:**")
                            for edu in educations[:2]:
                                degree = edu.get('degree', 'N/A')
                                school = edu.get('school', 'N/A')
                                field = edu.get('field_of_study', '')
                                end_year = edu.get('end_year', 'Present')
                                
                                if field:
                                    st.write(f"- {degree} in {field}, {school} ({end_year})")
                                else:
                                    st.write(f"- {degree}, {school} ({end_year})")
                    
                    with col2:
                        # Score breakdown
                        st.write("**Score Breakdown:**")
                        st.progress(breakdown.get('experience_level', 0) / 20, text=f"Experience: {breakdown.get('experience_level', 0):.0f}/20")
                        st.progress(breakdown.get('skills', 0) / 30, text=f"Skills: {breakdown.get('skills', 0):.0f}/30")
                        st.progress(breakdown.get('education', 0) / 20, text=f"Education: {breakdown.get('education', 0):.0f}/20")
                        st.progress(breakdown.get('recency', 0) / 15, text=f"Recency: {breakdown.get('recency', 0):.0f}/15")
                        st.progress(breakdown.get('location', 0) / 10, text=f"Location: {breakdown.get('location', 0):.0f}/10")
                    
                    # Why this score
                    with st.expander("💡 Why This Score?"):
                        for reason in reasons[:8]:
                            st.write(f"• {reason}")
                    
                    # Recent experience
                    experiences = candidate.get('experiences', [])
                    if experiences:
                        with st.expander("💼 Recent Experience"):
                            for exp in experiences[:3]:
                                st.write(f"**{exp.get('title', 'N/A')}** at {exp.get('company', 'N/A')}")
                                st.write(f"_{exp.get('duration', 'N/A')}_")
                                if exp.get('description'):
                                    st.caption(exp['description'][:150] + "...")
                                st.write("")
                    
                    # LinkedIn link
                    linkedin_url = candidate.get('linkedin_url', '')
                    if linkedin_url:
                        st.markdown(f"[🔗 View LinkedIn Profile]({linkedin_url})")
                    
                    st.divider()
            
            # Download results
            st.download_button(
                label="📥 Download Results as JSON",
                data=json.dumps(result, indent=2),
                file_name="candidate_results.json",
                mime="application/json"
            )
        
        else:
            st.warning("No candidates found matching the criteria. Try adjusting your filters or lowering the minimum score threshold.")
    
    else:
        st.info("👈 Enter a job description and click 'Search for Candidates' to get started!")

# Footer
st.divider()
st.caption("🤖 AI Recruiting Agent | Powered by Gemini & LinkedIn APIs")