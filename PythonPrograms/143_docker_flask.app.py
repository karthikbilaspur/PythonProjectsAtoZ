from flask import Flask, jsonify, request, abort
from flask_cors import CORS
import logging
import os

app = Flask(__name__)
CORS(app)  # Allow cross-origin requests if your frontend is separate

# Basic logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# In-memory "database" for demo purposes
items_db = [{"id": 1, "name": "Sample Item"}]
next_id = 2

@app.route("/")
def home():
    return jsonify({
        "message": "Flask API is running 🚀",
        "version": "1.1.0",
        "endpoints": ["/api/health", "/api/echo", "/api/items"]
    })

@app.route("/api/health")
def health():
    return jsonify({"status": "OK"})

@app.route("/api/echo", methods=["POST"])
def echo():
    if not request.is_json:
        abort(400, description="Request must be JSON")
    
    data = request.get_json()
    if data is None:
        abort(400, description="Invalid JSON payload")
    
    logger.info(f"Echo endpoint received: {data}")
    return jsonify({
        "you_sent": data,
        "received_keys": list(data.keys()) if isinstance(data, dict) else None
    })

# New: Basic CRUD for "items"
@app.route("/api/items", methods=["GET"])
def get_items():
    """Return all items"""
    return jsonify({"items": items_db, "count": len(items_db)})

@app.route("/api/items", methods=["POST"])
def create_item():
    """Create a new item"""
    global next_id
    if not request.is_json:
        abort(400, description="Request must be JSON")
    
    data = request.get_json()
    if not data or "name" not in data:
        abort(400, description="Missing required field: 'name'")
    
    new_item = {"id": next_id, "name": data["name"]}
    items_db.append(new_item)
    next_id += 1
    
    logger.info(f"Created item: {new_item}")
    return jsonify(new_item), 201  # 201 = Created

@app.route("/api/items/<int:item_id>", methods=["GET"])
def get_item(item_id):
    """Get single item by ID"""
    item = next((item for item in items_db if item["id"] == item_id), None)
    if item is None:
        abort(404, description=f"Item {item_id} not found")
    return jsonify(item)

@app.route("/api/items/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    """Delete item by ID"""
    global items_db
    item = next((item for item in items_db if item["id"] == item_id), None)
    if item is None:
        abort(404, description=f"Item {item_id} not found")
    
    items_db = [item for item in items_db if item["id"] != item_id]
    logger.info(f"Deleted item {item_id}")
    return jsonify({"message": f"Item {item_id} deleted"}), 200

# Global error handlers so you always return JSON, not HTML error pages
@app.errorhandler(400)
def bad_request(e):
    return jsonify({"error": "Bad Request", "message": str(e.description)}), 400

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not Found", "message": str(e.description)}), 404

@app.errorhandler(500)
def server_error(e):
    logger.error(f"Server error: {e}")
    return jsonify({"error": "Internal Server Error"}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "False").lower() == "true"
    # host=0.0.0.0 still important for Docker
    app.run(host="0.0.0.0", port=port, debug=debug_mode)