import os
import requests
from dotenv import load_dotenv

load_dotenv()

def ask_claude(prompt, system_message=None):
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not found in environment variables")
    
    if system_message is None:
        system_message = """You are a helpful assistant that extracts work log information from natural language.
        Always respond with valid JSON in this exact format:
        {"issue": "ISSUE-KEY", "timeSpent": "Xh Ym", "comment": "Work description"}
        
        Examples:
        - "2 hours on PROJ-123 fixing login bug" -> {"issue": "PROJ-123", "timeSpent": "2h", "comment": "fixing login bug"}
        - "spent 1.5h on ABC-456 code review" -> {"issue": "ABC-456", "timeSpent": "1h 30m", "comment": "code review"}
        - "30 minutes debugging DEF-789" -> {"issue": "DEF-789", "timeSpent": "30m", "comment": "debugging"}
        
        If issue key is not provided, use "UNKNOWN-000" as placeholder.
        Keep comments concise and professional."""
    
    try:
        response = requests.post("https://api.anthropic.com/v1/messages", 
            json={
                "model": "claude-3-5-sonnet-20241022",
                "max_tokens": 1000,
                "system": system_message,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            },
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json"
            },
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        
        print(f"data is: {data}")
        
        if 'content' not in data or not data['content']:
            raise ValueError("Invalid response format from Claude API")
            
        return data['content'][0]['text']
    
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Claude API request failed: {e}")
    except (KeyError, IndexError) as e:
        raise ValueError(f"Unexpected response format: {e}")