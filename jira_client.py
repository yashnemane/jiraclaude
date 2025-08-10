import os
import requests
from dotenv import load_dotenv

load_dotenv()

email = os.getenv("JIRA_EMAIL")
token = os.getenv("JIRA_API_TOKEN")
base_url = os.getenv("JIRA_BASE_URL")

if not all([email, token, base_url]):
    raise ValueError("Missing required environment variables: JIRA_EMAIL, JIRA_API_TOKEN, JIRA_BASE_URL")

auth = (email, token)

def get_my_tickets(status=None):
    try:
        print(f"Connecting to: {base_url}")
        
        # Build JQL query with proper escaping for status
        jql = "assignee=currentuser()"
        if status:
            # Handle spaces in status names properly
            status = status.replace(" ", "\\ ")
            jql += f' AND status = "{status}"'
        
        print(f"JQL Query: {jql}")
        
        response = requests.get(
            f"{base_url}/rest/api/3/search",
            headers={"Accept": "application/json"},
            auth=auth,
            params={
                "jql": jql,
                "maxResults": 50,
                "fields": "summary,status"
            },
            timeout=30
        )
        
        response.raise_for_status()
        data = response.json()
        
        # Format issues for easier consumption
        formatted_issues = []
        for issue in data.get("issues", []):
            formatted_issues.append({
                "key": issue["key"],
                "summary": issue["fields"]["summary"],
                "status": issue["fields"]["status"]["name"]
            })
        
        print(f"Found {len(formatted_issues)} tickets with status '{status}'")
        return formatted_issues
        
    except requests.exceptions.RequestException as e:
        print(f"Error fetching tickets: {str(e)}")
        if hasattr(e, 'response'):
            print(f"Response content: {e.response.text}")
        raise

def add_worklog(issue_key, comment, time_spent, started):
    try:
        # auth, base_url = _get_auth()
        
        worklog_data = {
            "comment": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [
                            {
                                "type": "text",
                                "text": comment
                            }
                        ]
                    }
                ]
            },
            "timeSpent": time_spent,
            "started": started
        }
        
        response = requests.post(
            f"{base_url}/rest/api/3/issue/{issue_key}/worklog",
            json=worklog_data,
            headers={"Content-Type": "application/json"},
            auth=auth,
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    
    except requests.exceptions.RequestException as e:
        print(f"Worklog error for {issue_key}: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"Response content: {e.response.text}")
        raise RuntimeError(f"Failed to add worklog to {issue_key}: {e}")

def get_worklogs(issue_key):
    try:
        # auth, base_url = _get_auth()
        response = requests.get(
            f"{base_url}/rest/api/3/issue/{issue_key}/worklog",
            headers={"Accept": "application/json"},
            auth=auth,
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Failed to fetch worklogs for {issue_key}: {e}")