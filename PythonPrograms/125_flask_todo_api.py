#!/usr/bin/env python3
"""
Flask Todo REST API
Endpoints:
  GET    /todos          - List all todos
  GET    /todos/<id>     - Get single todo
  POST   /todos          - Create todo
  PUT    /todos/<id>     - Update todo
  DELETE /todos/<id>     - Delete todo
  GET    /health         - Health check
"""

from flask import Flask, request, jsonify
from datetime import datetime
import uuid

app = Flask(__name__)

# In-memory store: {id: {todo}}
TODOS = {}
# Preload some data for testing
TODOS["1"] = {
    "id": "1",
    "title": "Learn Flask",
    "description": "Build REST APIs with Flask",
    "completed": False,
    "created_at": datetime.now().isoformat(),
    "updated_at": datetime.now().isoformat()
}

def error_response(message, status_code):
    """Standard error JSON format"""
    return jsonify({"error": message, "status": status_code}), status_code

def validate_todo_data(data, require_title=False):
    """Basic validation for POST/PUT"""
    if require_title and "title" not in data:
        return "Missing required field: title"
    if "title" in data and not isinstance(data["title"], str):
        return "Field 'title' must be a string"
    if "completed" in data and not isinstance(data["completed"], bool):
        return "Field 'completed' must be boolean"
    return None

@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint"""
    return jsonify({"status": "ok", "timestamp": datetime.now().isoformat()}), 200

@app.route("/todos", methods=["GET"])
def get_todos():
    """GET /todos - List all todos with optional filters"""
    completed = request.args.get("completed")
    
    results = list(TODOS.values())
    
    if completed is not None:
        if completed.lower() == "true":
            results = [t for t in results if t["completed"]]
        elif completed.lower() == "false":
            results = [t for t in results if not t["completed"]]
        else:
            return error_response("Query param 'completed' must be true or false", 400)
    
    return jsonify({
        "count": len(results),
        "todos": results
    }), 200

@app.route("/todos/<string:todo_id>", methods=["GET"])
def get_todo(todo_id):
    """GET /todos/<id> - Get single todo"""
    todo = TODOS.get(todo_id)
    if not todo:
        return error_response(f"Todo {todo_id} not found", 404)
    return jsonify(todo), 200

@app.route("/todos", methods=["POST"])
def create_todo():
    """POST /todos - Create new todo"""
    if not request.is_json:
        return error_response("Content-Type must be application/json", 400)
    
    data = request.get_json()
    validation_err = validate_todo_data(data, require_title=True)
    if validation_err:
        return error_response(validation_err, 400)
    
    todo_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    
    new_todo = {
        "id": todo_id,
        "title": data["title"].strip(),
        "description": data.get("description", "").strip(),
        "completed": data.get("completed", False),
        "created_at": now,
        "updated_at": now
    }
    
    TODOS[todo_id] = new_todo
    return jsonify(new_todo), 201

@app.route("/todos/<string:todo_id>", methods=["PUT"])
def update_todo(todo_id):
    """PUT /todos/<id> - Update existing todo"""
    todo = TODOS.get(todo_id)
    if not todo:
        return error_response(f"Todo {todo_id} not found", 404)
    
    if not request.is_json:
        return error_response("Content-Type must be application/json", 400)
    
    data = request.get_json()
    validation_err = validate_todo_data(data)
    if validation_err:
        return error_response(validation_err, 400)
    
    # Update allowed fields
    if "title" in data:
        todo["title"] = data["title"].strip()
    if "description" in data:
        todo["description"] = data["description"].strip()
    if "completed" in data:
        todo["completed"] = data["completed"]
    
    todo["updated_at"] = datetime.now().isoformat()
    
    return jsonify(todo), 200

@app.route("/todos/<string:todo_id>", methods=["DELETE"])
def delete_todo(todo_id):
    """DELETE /todos/<id> - Delete todo"""
    todo = TODOS.pop(todo_id, None)
    if not todo:
        return error_response(f"Todo {todo_id} not found", 404)
    return jsonify({"message": f"Todo {todo_id} deleted", "todo": todo}), 200

@app.errorhandler(404)
def not_found(e):
    return error_response("Endpoint not found", 404)

@app.errorhandler(405)
def method_not_allowed(e):
    return error_response("Method not allowed on this endpoint", 405)

if __name__ == "__main__":
    print("Starting Flask Todo API...")
    print("Endpoints: GET/POST /todos, GET/PUT/DELETE /todos/<id>")
    app.run(debug=True, host="0.0.0", port=5000)