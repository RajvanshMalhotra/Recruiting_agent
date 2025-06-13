# Agent router - executes actions based on brain decisions


class ActionRouter:
    """Routes and executes actions based on brain decisions"""
    
    def __init__(self, tools):
        self.tools = tools
    
    def execute(self, decision: dict, state):
        """
        Execute the decided action and update state
        
        Args:
            decision: Dict with 'action' and 'reasoning' keys
            state: Current AgentState
        """
        action = decision.get("action", "stop")
        reasoning = decision.get("reasoning", "")
        
        print(f"\nExecuting action: {action}")
        print(f"Reasoning: {reasoning}")
        
        try:
            if action == "parse_job":
                self._execute_parse_job(state)
            
            elif action == "search":
                self._execute_search(state)
            
            elif action == "stop":
                self._execute_stop(state)
            
            else:
                print(f"Unknown action: {action}, stopping")
                state.done = True
        
        except Exception as e:
            error_msg = f"Error executing {action}: {str(e)}"
            print(f"ERROR: {error_msg}")
            state.set_error(error_msg)
    
    def _execute_parse_job(self, state):
        """Parse the job description"""
        if state.job_parsed:
            print("Job already parsed, skipping")
            return
        
        print(f"Parsing job description...")
        parsed = self.tools.parser.parse(state.job_description)
        
        if not parsed or not parsed.get("title"):
            state.set_error("Failed to parse job description - no title found")
            return
        
        state.mark_job_parsed(parsed)
        print(f"Parsed job: {parsed.get('title', 'Unknown')}")
    
    def _execute_search(self, state):
        """Search for candidates"""
        if not state.job_parsed:
            print("Cannot search - job not yet parsed")
            state.set_error("Cannot search without parsed job info")
            return
        
        if state.search_attempted:
            print("Search already attempted, skipping")
            return
        
        print(f"Searching for candidates...")
        
        try:
            # Get enriched profiles (not scored yet)
            profiles = self.tools.search.run(state.parsed_job)
            
            if profiles:
                # NOW score them using the rubric
                print(f"\n📊 Scoring {len(profiles)} candidates using comprehensive rubric...")
                scored_candidates = []
                
                for candidate in profiles:
                    # Get comprehensive score
                    score_result = self.tools.scorer.score_candidate(candidate, state.parsed_job)
                    
                    # Add scoring info to candidate
                    candidate["_score"] = score_result["total_score"]
                    candidate["_grade"] = score_result["grade"]
                    candidate["_score_breakdown"] = score_result["breakdown"]
                    candidate["_score_reasons"] = score_result["reasons"]
                    
                    scored_candidates.append(candidate)
                
                # Sort by score (highest first)
                scored_candidates.sort(key=lambda x: x.get("_score", 0), reverse=True)
                
                # Filter: only keep candidates with score >= 35 (grade C or better)
                filtered_candidates = [c for c in scored_candidates if c.get("_score", 0) >= 35]
                
                print(f"\n📊 Scoring Results:")
                print(f"   • Total profiles: {len(profiles)}")
                print(f"   • After scoring & filtering (≥35): {len(filtered_candidates)}")
                
                if filtered_candidates:
                    print(f"\n   🏆 Top 5 Matches:")
                    for i, c in enumerate(filtered_candidates[:5], 1):
                        print(f"   {i}. {c['name']:<30} | Score: {c['_score']:.1f}/100 | {c['_grade']}")
                
                state.mark_search_attempted(success=True, results=filtered_candidates)
                print(f"Search successful: found {len(filtered_candidates)} qualified candidates")
            else:
                state.mark_search_attempted(success=False, results=[])
                print("Search completed but no candidates found")
        
        except Exception as e:
            print(f"Search failed: {e}")
            import traceback
            traceback.print_exc()
            state.mark_search_attempted(success=False, results=[])
            state.set_error(f"Search failed: {str(e)}")
    
    def _execute_stop(self, state):
        """Stop execution"""
        print("Stopping agent execution")
        state.done = True