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

def safe_float(value, default=0.0):
    """Safely convert value to float"""
    try:
        return float(value) if value is not None else default
    except (ValueError, TypeError):
        return default

def safe_str(value, default='N/A'):
    """Safely convert value to string"""
    return str(value) if value is not None else default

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
            # Create progress container
            progress_container = st.container()
            
            with progress_container:
                progress_bar = st.progress(0, text="Starting search...")
                status_text = st.empty()
                
                try:
                    # Create preferences
                    preferences = SearchPreferences(
                        prefer_elite_schools=use_school_filter,
                        elite_schools=schools if use_school_filter else [],
                        use_location_filter=use_location_filter,
                        preferred_locations=locations if use_location_filter else []
                    )
                    
                    # Update progress
                    progress_bar.progress(10, text="Creating agent...")
                    status_text.text("🤖 Initializing AI recruiting agent...")
                    
                    # Create agent
                    agent = RecruiterAgent(preferences=preferences)
                    
                    # Update progress
                    progress_bar.progress(20, text="Parsing job description...")
                    status_text.text("📝 Analyzing job requirements with AI...")
                    
                    # Run search
                    progress_bar.progress(30, text="Searching LinkedIn...")
                    status_text.text("🔍 Searching for candidates (this may take 1-2 minutes)...")
                    
                    result = agent.run({
                        "description": job_description,
                        "job_id": "streamlit_job"
                    })
                    
                    # Update progress
                    progress_bar.progress(90, text="Processing results...")
                    status_text.text("📊 Scoring candidates using rubric...")
                    
                    # Filter by minimum score
                    all_candidates = result.get('candidates') or []
                    filtered_candidates = [
                        c for c in all_candidates
                        if c is not None and safe_float(c.get('_score'), 0) >= min_score
                    ][:max_results]
                    
                    # Complete
                    progress_bar.progress(100, text="Complete!")
                    status_text.text(f"✅ Found {len(filtered_candidates)} qualified candidates!")
                    
                    # Store in session state
                    st.session_state.result = result
                    st.session_state.filtered_candidates = filtered_candidates
                    st.session_state.search_completed = True
                    
                    st.success(f"✅ Search complete! Found {len(filtered_candidates)} qualified candidates!")
                    
                    # Show quick stats
                    if filtered_candidates:
                        avg_score = sum(safe_float(c.get('_score'), 0) for c in filtered_candidates) / len(filtered_candidates)
                        st.info(f"📊 Average candidate score: {avg_score:.1f}/100")
                    
                    st.balloons()
                    
                    # Auto-switch to results tab
                    st.info("👉 Switch to the 'Results' tab to see detailed candidate profiles!")
                    
                except Exception as e:
                    progress_bar.empty()
                    status_text.empty()
                    st.error(f"❌ Error: {str(e)}")
                    with st.expander("🔍 Error Details"):
                        st.code(str(e))
                        import traceback
                        st.code(traceback.format_exc())

with tab2:
    if st.session_state.get('search_completed', False):
        result = st.session_state.get('result') or {}
        candidates = st.session_state.get('filtered_candidates') or []
        
        # Safety check
        if result is None:
            result = {}
        if candidates is None:
            candidates = []
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            total = result.get('total_candidates')
            st.metric("Total Found", safe_str(total, '0'))
        
        with col2:
            st.metric("Qualified", str(len(candidates)))
        
        with col3:
            if candidates:
                avg_score = sum(safe_float(c.get('_score'), 0) for c in candidates) / len(candidates)
                st.metric("Avg Score", f"{avg_score:.1f}/100")
            else:
                st.metric("Avg Score", "N/A")
        
        with col4:
            metrics = result.get('metrics') or {}
            search_time = safe_float(metrics.get('search_time') if metrics else None, 0)
            st.metric("Search Time", f"{search_time:.1f}s")
        
        st.divider()
        
        # Parsed Job Info
        with st.expander("📋 Parsed Job Requirements"):
            parsed_job = result.get('parsed_job') or {}
            if parsed_job is None:
                parsed_job = {}
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Title:**", safe_str(parsed_job.get('title')))
                st.write("**Experience Level:**", safe_str(parsed_job.get('experience_level')))
                
                req_skills = parsed_job.get('required_skills') or []
                if req_skills:
                    st.write("**Required Skills:**")
                    for skill in req_skills[:5]:
                        if skill:
                            st.write(f"- {skill}")
            
            with col2:
                pref_skills = parsed_job.get('preferred_skills') or []
                if pref_skills:
                    st.write("**Preferred Skills:**")
                    for skill in pref_skills[:5]:
                        if skill:
                            st.write(f"- {skill}")
        
        st.divider()
        
        # Candidates
        if candidates:
            st.header(f"🏆 Top {len(candidates)} Candidates")
            
            for i, candidate in enumerate(candidates, 1):
                # Safety check
                if candidate is None:
                    continue
                    
                score = safe_float(candidate.get('_score'), 0)
                grade = safe_str(candidate.get('_grade'))
                breakdown = candidate.get('_score_breakdown') or {}
                reasons = candidate.get('_score_reasons') or []
                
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
                        <h3>#{i} {safe_str(candidate.get('name'), 'Unknown')}</h3>
                        <span class="score-badge {grade_class}">{score:.1f}/100 - {grade}</span>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Details in columns
                    col1, col2 = st.columns([2, 1])
                    
                    with col1:
                        st.write("**Headline:**", safe_str(candidate.get('headline')))
                        st.write("**Location:**", safe_str(candidate.get('location')))
                        st.write("**Current Role:**", safe_str(candidate.get('job_title')))
                        st.write("**Company:**", safe_str(candidate.get('company')))
                        
                        # Education
                        educations = candidate.get('educations') or []
                        if educations:
                            st.write("**Education:**")
                            for edu in educations[:2]:
                                if edu is None:
                                    continue
                                degree = safe_str(edu.get('degree'))
                                school = safe_str(edu.get('school'))
                                field = safe_str(edu.get('field_of_study'), '')
                                end_year = safe_str(edu.get('end_year'), 'Present')
                                
                                if field and field != 'N/A':
                                    st.write(f"- {degree} in {field}, {school} ({end_year})")
                                else:
                                    st.write(f"- {degree}, {school} ({end_year})")
                    
                    with col2:
                        # Score breakdown
                        st.write("**Score Breakdown:**")
                        exp_score = safe_float(breakdown.get('experience_level'), 0)
                        skills_score = safe_float(breakdown.get('skills'), 0)
                        edu_score = safe_float(breakdown.get('education'), 0)
                        recency_score = safe_float(breakdown.get('recency'), 0)
                        loc_score = safe_float(breakdown.get('location'), 0)
                        
                        st.progress(min(exp_score / 20, 1.0), text=f"Experience: {exp_score:.0f}/20")
                        st.progress(min(skills_score / 30, 1.0), text=f"Skills: {skills_score:.0f}/30")
                        st.progress(min(edu_score / 20, 1.0), text=f"Education: {edu_score:.0f}/20")
                        st.progress(min(recency_score / 15, 1.0), text=f"Recency: {recency_score:.0f}/15")
                        st.progress(min(loc_score / 10, 1.0), text=f"Location: {loc_score:.0f}/10")
                    
                    # Why this score
                    if reasons:
                        with st.expander("💡 Why This Score?"):
                            for reason in reasons[:8]:
                                st.write(f"• {reason}")
                    
                    # Recent experience
                    experiences = candidate.get('experiences') or []
                    if experiences:
                        with st.expander("💼 Recent Experience"):
                            for exp in experiences[:3]:
                                if exp is None:
                                    continue
                                title = safe_str(exp.get('title'))
                                company = safe_str(exp.get('company'))
                                duration = safe_str(exp.get('duration'))
                                description = exp.get('description', '')
                                
                                st.write(f"**{title}** at {company}")
                                st.write(f"_{duration}_")
                                if description:
                                    desc_str = str(description)[:150]
                                    st.caption(desc_str + "..." if len(str(description)) > 150 else desc_str)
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
st.caption("🤖 AI Recruiting Agent | Powered by AI & LinkedIn APIs")