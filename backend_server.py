from flask import Flask, request, jsonify
from flask_cors import CORS
import json
from datetime import datetime
from jira_client import get_my_tickets, add_worklog, get_worklogs
from claude_client import ask_claude
import traceback

app = Flask(__name__)
CORS(app)

# Store tickets in memory for quick access
cached_tickets = []

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "healthy", "timestamp": datetime.now().isoformat()})

@app.route('/tickets', methods=['GET'])
def fetch_tickets():
    global cached_tickets
    try:
        status = request.args.get('status')
        print(f"Fetching tickets from Jira... Status filter: {status}")
        
        # Get tickets with status filter
        tickets = get_my_tickets(status=status)
        
        # Update cache with filtered results
        cached_tickets = tickets
            
        return jsonify({
            "success": True,
            "data": tickets,
            "count": len(tickets),
            "status": status
        })
    except Exception as e:
        print(f"Error fetching tickets: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/tickets/cached', methods=['GET'])
def get_cached_tickets():
    return jsonify({
        "success": True,
        "data": cached_tickets,
        "count": len(cached_tickets)
    })

@app.route('/worklog', methods=['POST'])
def add_work_log():
    try:
        data = request.get_json()
        issue_key = data.get('issue_key')
        comment = data.get('comment')
        time_spent = data.get('time_spent')
        started = data.get('started', datetime.now().strftime("%Y-%m-%dT%H:%M:%S.000+0000"))
        
        if not all([issue_key, comment, time_spent]):
            return jsonify({
                "success": False,
                "error": "Missing required fields: issue_key, comment, time_spent"
            }), 400
        
        print(f"Adding worklog: {time_spent} to {issue_key}")
        result = add_worklog(issue_key, comment, time_spent, started)
        
        return jsonify({
            "success": True,
            "data": result,
            "message": f"Worklog added to {issue_key}"
        })
        
    except Exception as e:
        print(f"Error adding worklog: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/worklog/<issue_key>', methods=['GET'])
def get_issue_worklogs(issue_key):
    try:
        worklogs = get_worklogs(issue_key)
        return jsonify({
            "success": True,
            "data": worklogs
        })
    except Exception as e:
        print(f"Error fetching worklogs for {issue_key}: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/claude/parse', methods=['POST'])
def parse_with_claude():
    try:
        data = request.get_json()
        user_input = data.get('input', '')
        
        if not user_input.strip():
            return jsonify({
                "success": False,
                "error": "Empty input provided"
            }), 400
        
        print(f"Processing with Claude: {user_input}")
        
        # Create context-aware prompt with available tickets
        tickets_context = ""
        if cached_tickets:
            ticket_list = "\n".join([f"- {t['key']}: {t['summary']}" for t in cached_tickets[:10]])
            tickets_context = f"\n\nAvailable tickets:\n{ticket_list}"
        
        prompt = f"Extract worklog information from: {user_input}{tickets_context}"
        claude_response = ask_claude(prompt)
        
        # Claude returns a structured response, we need to extract the text content
        if isinstance(claude_response, dict):
            # Extract text from Claude's response structure
            content = claude_response.get('content', [])
            if content and isinstance(content, list):
                text = content[0].get('text', '')
            else:
                text = str(claude_response)
        else:
            text = str(claude_response)
            
        print(f"Claude raw response: {text}")
        
        # Try to find and parse JSON within the response
        try:
            # Look for JSON-like structure in the text
            import re
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                parsed_data = json.loads(json_str)
            else:
                raise ValueError("No JSON structure found in Claude's response")
            
            # Validate required fields
            required_fields = ["issue", "timeSpent", "comment"]
            if not all(field in parsed_data for field in required_fields):
                raise ValueError(f"Missing required fields: {required_fields}")
            
            return jsonify({
                "success": True,
                "data": {
                    "issue_key": parsed_data["issue"],
                    "time_spent": parsed_data["timeSpent"],
                    "comment": parsed_data["comment"],
                    "raw_response": text
                }
            })
            
        except (json.JSONDecodeError, ValueError) as e:
            return jsonify({
                "success": False,
                "error": f"Failed to parse Claude response: {str(e)}",
                "raw_response": text
            }), 500
            
    except Exception as e:
        print(f"Error processing with Claude: {e}")
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/claude/process-and-log', methods=['POST'])
def process_and_log():
    """Combined endpoint that parses with Claude and logs the work"""
    try:
        data = request.get_json()
        if not data or 'input' not in data:
            return jsonify({"success": False, "error": "Missing input"}), 400

        user_input = data['input']
        started = data.get('started')  # Get the started time from request

        # Parse the input with Claude
        parsed_result = ask_claude(user_input)
        parsed_data = json.loads(parsed_result)

        # Add worklog to Jira
        result = add_worklog(
            issue_key=parsed_data['issue'],
            comment=parsed_data['comment'],
            time_spent=parsed_data['timeSpent'],
            started=started  # Pass the started time to Jira
        )

        return jsonify({
            "success": True,
            "message": f"Work logged successfully to {parsed_data['issue']}",
            "data": result
        })

    except Exception as e:
        print(f"Error in process_and_log: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

if __name__ == '__main__':
    print("Starting Jira Backend Server...")
    print("Endpoints available:")
    print("- GET  /health - Health check")
    print("- GET  /tickets - Fetch tickets from Jira")
    print("- GET  /tickets/cached - Get cached tickets")
    print("- POST /worklog - Add worklog")
    print("- GET  /worklog/<issue_key> - Get worklogs")
    print("- POST /claude/parse - Parse input with Claude")
    print("- POST /claude/process-and-log - Parse and log in one step")
    
    # Try to fetch tickets on startup
    try:
        print("\nFetching initial tickets...")
        tickets = get_my_tickets()
        cached_tickets = tickets
        print(f"Loaded {len(tickets)} tickets into cache")
    except Exception as e:
        print(f"Warning: Could not fetch tickets on startup: {e}")
    
    app.run(host='127.0.0.1', port=3000, debug=True)