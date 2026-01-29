from flask import Flask, request, jsonify, render_template
from pymongo import MongoClient
import datetime
import dateutil.parser
import os
from dotenv import load_dotenv
import dns.resolver

# Load environment variables
load_dotenv()

# ACK: Patch for local DNS issue (888.0.0.0 error)
try:
    dns.resolver.default_resolver = dns.resolver.Resolver(configure=False)
    dns.resolver.default_resolver.nameservers = ['8.8.8.8']
except Exception as e:
    print(f"Warning: Could not patch DNS resolver: {e}")

app = Flask(__name__)

# MongoDB Configuration
# Default to local if not set
mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
client = MongoClient(mongo_uri)
db = client['webhook_db']
collection = db['events']

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/webhook', methods=['POST'])
def webhook_receiver():
    event_type = request.headers.get('X-GitHub-Event')
    payload = request.json
    
    data = None
    
    try:
        if event_type == 'push':
            # Handle PUSH
            # Format: {author} pushed to {to_branch} on {timestamp}
            author = payload.get('pusher', {}).get('name')
            ref = payload.get('ref', '')
            to_branch = ref.split('/')[-1] if ref else 'unknown'
            timestamp_str = payload.get('head_commit', {}).get('timestamp')
            
            # Use current time if timestamp is missing or parse it
            if timestamp_str:
                timestamp = dateutil.parser.isoparse(timestamp_str)
            else:
                timestamp = datetime.datetime.now(datetime.timezone.utc)
            
            data = {
                "request_id": payload.get('head_commit', {}).get('id', 'unknown'), # simplified commit hash
                "author": author,
                "action": "PUSH",
                "from_branch": payload.get('ref'), # Not strictly used in display but good to store
                "to_branch": to_branch,
                "timestamp": timestamp
            }
            
        elif event_type == 'pull_request':
            # Handle PR and MERGE
            action = payload.get('action')
            pr = payload.get('pull_request', {})
            merged = pr.get('merged', False)
            
            author = pr.get('user', {}).get('login')
            from_branch = pr.get('head', {}).get('ref')
            to_branch = pr.get('base', {}).get('ref')
            
            if action == 'closed' and merged:
                # MERGE
                # Format: {author} merged branch {from_branch} to {to_branch} on {timestamp}
                timestamp_str = pr.get('merged_at')
                event_action = "MERGE"
            else:
                # PULL_REQUEST
                # Format: {author} submitted a pull request from {from_branch} to {to_branch} on {timestamp}
                timestamp_str = pr.get('created_at')
                event_action = "PULL_REQUEST"
                
            if timestamp_str:
                 timestamp = dateutil.parser.isoparse(timestamp_str)
            else:
                 timestamp = datetime.datetime.now(datetime.timezone.utc)

            data = {
                "request_id": str(pr.get('id', 'unknown')),
                "author": author,
                "action": event_action,
                "from_branch": from_branch,
                "to_branch": to_branch,
                "timestamp": timestamp
            }
        
        if data:
            collection.insert_one(data)
            return jsonify({"status": "success", "message": "Event received"}), 200
        else:
            return jsonify({"status": "ignored", "message": "Event type not handled"}), 200

    except Exception as e:
        print(f"Error processing webhook: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/events', methods=['GET'])
def get_events():
    # Fetch latest 10 events, sorted by timestamp descending
    events_cursor = collection.find().sort("timestamp", -1).limit(10)
    events = []
    
    for event in events_cursor:
        # Format timestamp for display
        # Required format: "1st April 2021 - 9:30 PM UTC"
        # We'll do simple formatting here or in JS. Doing it here for consistency.
        dt = event['timestamp']
        # Helper to format date with suffix (st, nd, rd, th)
        def suffix(d):
            return 'th' if 11<=d<=13 else {1:'st',2:'nd',3:'rd'}.get(d%10, 'th')
        
        date_str = f"{dt.day}{suffix(dt.day)} {dt.strftime('%B %Y - %I:%M %p UTC')}"
        
        events.append({
            "author": event.get('author'),
            "action": event.get('action'),
            "from_branch": event.get('from_branch'),
            "to_branch": event.get('to_branch'),
            "timestamp": date_str
        })
        
    return jsonify(events)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
