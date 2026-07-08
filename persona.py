import sys
import os
from info_collector import Runnable, InfoCollectorRunnable

class PersonaGeneratorRunnable(Runnable):
    """
    A runnable that takes the output of InfoCollectorRunnable and computes
    the developer's Primary, Secondary personas, and Traits using a scoring mechanism.
    """
    def invoke(self, input_data):
        profile = input_data.get('profile', {})
        repos = input_data.get('repositories', [])
        languages = input_data.get('languages_aggregate', {})

        # Aggregation
        total_repos = len(repos)
        created_repos = len([r for r in repos if not r.get('is_fork')])
        forked_repos = total_repos - created_repos
        archived_repos = len([r for r in repos if r.get('is_archived')])
        total_stars = sum([r.get('stars', 0) for r in repos])
        total_forks = sum([r.get('forks', 0) for r in repos])
        total_issues_handled = sum([r.get('issues', {}).get('closed', 0) for r in repos])
        total_prs = sum([r.get('pull_requests', {}).get('open', 0) + r.get('pull_requests', {}).get('closed', 0) for r in repos])
        
        followers = profile.get('followers_count', 0)
        years_on_github = profile.get('years_on_github', 1)

        # Active weeks calculation (proxy for activity frequency)
        total_commits = 0
        active_weeks_set = set()
        for r in repos:
            activity = r.get('commit_activity_last_52_weeks', [])
            if activity:
                for w in activity:
                    c = w.get('commits', 0)
                    if c > 0:
                        total_commits += c
                        active_weeks_set.add(w.get('week'))
        active_weeks = len(active_weeks_set)

        # Max Language
        max_lang_pct = 0
        if languages:
            max_lang_pct = max(languages.values())

        # Parameters dict for console output
        params = {
            "Total Repositories": total_repos,
            "Created Repositories": created_repos,
            "Forked Repositories": forked_repos,
            "Archived Repositories": archived_repos,
            "Total Stars": total_stars,
            "Total Forks": total_forks,
            "Total Commits (last year)": total_commits,
            "Active Weeks (last year)": active_weeks,
            "Total PRs": total_prs,
            "Issues Handled": total_issues_handled,
            "Followers": followers,
            "Years on GitHub": years_on_github,
            "Max Language %": max_lang_pct
        }

        # SCORING (Strict scores based on differentiating actions)
        scores = {}

        # 1. Builder Personas
        scores['Builder'] = (total_stars * 2) + (created_repos * 0.2) + (total_commits / 50)
        scores['Experimental Hacker'] = (archived_repos * 1.5) + (total_repos * 0.5)

        # 2. Open Source Personas
        scores['Open Source Contributor'] = (total_prs * 1.5) + (forked_repos * 1)
        scores['Maintainer'] = (total_issues_handled * 1.5) + (total_stars * 0.5)
        scores['Bug Hunter'] = (total_issues_handled * 2)

        # 4. Collaboration Personas
        scores['Community Mentor'] = (followers * 1.5) + (total_issues_handled * 0.5)

        # Gather topics for trait analysis
        all_topics = []
        for r in repos:
            all_topics.extend(r.get('topics', []))
        all_topics = [t.lower() for t in all_topics]
        
        ai_topics = ['machine-learning', 'deep-learning', 'ai', 'llm', 'nlp', 'pytorch', 'tensorflow', 'keras', 'scikit-learn', 'data-science']
        ai_topic_count = sum([1 for t in all_topics if t in ai_topics])

        # 3. Engineering Personas (Rule based)
        eng_personas = []
        frontend_langs = ['JavaScript', 'TypeScript', 'HTML', 'CSS', 'Vue', 'Svelte']
        backend_langs = ['Go', 'Rust', 'Java', 'C#', 'PHP', 'Ruby', 'C++']
        data_langs = ['Python', 'Jupyter Notebook', 'R', 'Julia']
        
        fe_score = sum([pct for lang, pct in languages.items() if lang in frontend_langs])
        be_score = sum([pct for lang, pct in languages.items() if lang in backend_langs])
        
        # Boost AI/Data score significantly if AI topics are found
        data_score = sum([pct for lang, pct in languages.items() if lang in data_langs]) + (ai_topic_count * 15)

        if fe_score > 30: eng_personas.append("Frontend Engineer")
        if be_score > 30: eng_personas.append("Backend Engineer")
        if data_score > 30: eng_personas.append("Data/AI Engineer")
        if fe_score > 20 and be_score > 20: eng_personas.append("Full Stack Engineer")

        # Threshold limits for main personas (must meet minimum to qualify)
        valid_personas = []
        if total_stars >= 5 or created_repos >= 5 or total_commits >= 50:
            valid_personas.append('Builder')
        if archived_repos >= 3 or total_repos >= 15:
            valid_personas.append('Experimental Hacker')
        if total_prs >= 5 or forked_repos >= 2:
            valid_personas.append('Open Source Contributor')
        if total_issues_handled >= 5 or (created_repos >= 2 and total_stars >= 10):
            valid_personas.append('Maintainer')
        if total_issues_handled >= 10:
            valid_personas.append('Bug Hunter')
        if followers >= 10 or total_issues_handled >= 10:
            valid_personas.append('Community Mentor')

        # Normalize Scores (0 to 1 range for the main personas)
        primary = None
        secondary = None
        
        if valid_personas:
            max_score = max([scores[p] for p in valid_personas])
            if max_score == 0: max_score = 1
            
            for p in valid_personas:
                scores[p] = scores[p] / max_score

            sorted_personas = sorted(valid_personas, key=lambda x: scores[x], reverse=True)
            primary = sorted_personas[0]
            secondary = sorted_personas[1] if len(sorted_personas) > 1 and scores[sorted_personas[1]] > 0 else None
        else:
            # Fallback for low-activity accounts
            if data_score > 30:
                primary = "AI Aspirant"
            elif fe_score > 30:
                primary = "Frontend Learner"
            elif be_score > 30:
                primary = "Backend Learner"
            else:
                primary = "Passionate Learner"

        # 5. Coding Style Personas (Rule based)
        traits = []
        if max_lang_pct < 30 and len(languages) > 3:
            traits.append("Polyglot")
        elif max_lang_pct > 70:
            traits.append("Specialist")
            
        if active_weeks > 40:
            traits.append("Consistent Coder")
        elif total_commits > 100 and active_weeks < 20:
            traits.append("Sprint Coder")

        traits.extend(eng_personas)

        # Select top traits
        final_traits = list(set(traits))[:4] # max 4 traits

        # Output payload
        persona_data = {
            "primary": primary,
            "secondary": secondary,
            "traits": final_traits,
            "raw_scores": scores,
            "parameters": params
        }
        
        input_data["persona"] = persona_data
        
        return input_data

