import sys
import os
from dotenv import load_dotenv

from info_collector import InfoCollectorRunnable, Runnable
from persona import PersonaGeneratorRunnable

if __name__ == "__main__":
    load_dotenv()
    
    if len(sys.argv) < 2:
        print("Usage: python main.py <github_username>")
        sys.exit(1)
        
    username_input = sys.argv[1]
    
    if not os.environ.get("GITHUB_TOKEN"):
        print("Please set GITHUB_TOKEN environment variable.")
        sys.exit(1)
        
    try:
        collector = InfoCollectorRunnable()
        generator = PersonaGeneratorRunnable()
        
        class PrintPersonaRunnable(Runnable):
            def invoke(self, input_data):
                p_data = input_data.get("persona", {})
                params = p_data.get("parameters", {})
                
                print("\n" + "="*40)
                print(" JUDGING PARAMETERS EXTRACTED")
                print("="*40)
                for k, v in params.items():
                    if isinstance(v, float):
                        print(f"{k}: {v:.1f}")
                    else:
                        print(f"{k}: {v}")
                        
                print("\n" + "="*40)
                print(" GENERATED PERSONA")
                print("="*40)
                print("Primary Persona")
                print("---------------")
                print(f"🌟 {p_data.get('primary')}\n")
                
                print("Secondary Persona")
                print("-----------------")
                print(f"⭐ {p_data.get('secondary')}\n")
                
                print("Traits")
                print("------")
                for t in p_data.get('traits', []):
                    print(f"• {t}")
                    
                print("="*40 + "\n")
                
                return input_data

        chain = collector | generator | PrintPersonaRunnable()
        
        print(f"Fetching data and generating persona for: {username_input}...")
        result = chain.invoke({"username": username_input})
        
    except Exception as e:
        import traceback
        print(f"Error: {e}")
        traceback.print_exc()
        sys.exit(1)
