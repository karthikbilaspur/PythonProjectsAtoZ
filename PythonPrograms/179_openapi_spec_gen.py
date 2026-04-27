import inspect
import json
from typing import get_type_hints, Callable, Dict, Any, List, Optional, Union
from pydantic import BaseModel
import typing

try:
    import yaml
except ImportError:
    yaml = None


class OpenAPIGenerator:
    def __init__(self, title="API", version="1.0.0"):
        self.title = title
        self.version = version
        self.routes = []
        self.schemas: Dict[str, Any] = {}

    # ----------------------------
    # Route Decorator
    # ----------------------------
    def route(self, path: str, method: str):
        def decorator(func: Callable):
            self.routes.append((path, method.lower(), func))
            return func
        return decorator

    # ----------------------------
    # Main Generator
    # ----------------------------
    def generate(self) -> Dict[str, Any]:
        paths = {}

        for path, method, func in self.routes:
            sig = inspect.signature(func)
            hints = get_type_hints(func)
            doc = inspect.getdoc(func) or ""

            parameters = []
            request_body = None

            for name, param in sig.parameters.items():
                ann = hints.get(name, str)

                # Detect Pydantic body
                if self._is_pydantic_model(ann) and method in ["post", "put", "patch"]:
                    request_body = {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": self._model_schema(ann)
                            }
                        },
                    }
                    continue

                schema = self._map_type(ann)

                if f"{{{name}}}" in path:
                    param_in = "path"
                    required = True
                else:
                    param_in = "query"
                    required = param.default is inspect._empty

                parameters.append({
                    "name": name,
                    "in": param_in,
                    "required": required,
                    "schema": schema,
                })

            # Response
            return_type = hints.get("return", str)
            response_schema = self._map_type(return_type)

            paths.setdefault(path, {})
            paths[path][method] = {
                "summary": doc.split("\n")[0] if doc else func.__name__,
                "description": doc,
                "parameters": parameters,
                "responses": {
                    "200": {
                        "description": "Success",
                        "content": {
                            "application/json": {
                                "schema": response_schema
                            }
                        },
                    }
                },
            }

            if request_body:
                paths[path][method]["requestBody"] = request_body

        return {
            "openapi": "3.0.0",
            "info": {"title": self.title, "version": self.version},
            "paths": paths,
            "components": {
                "schemas": self.schemas
            },
        }

    # ----------------------------
    # Type Mapping
    # ----------------------------
    def _map_type(self, t):
        origin = typing.get_origin(t)
        args = typing.get_args(t)

        if self._is_pydantic_model(t):
            return self._model_schema(t)

        if origin is list or origin is List:
            return {
                "type": "array",
                "items": self._map_type(args[0] if args else str)
            }

        if origin is Union:
            if type(None) in args:
                non_null = [a for a in args if a is not type(None)][0]
                schema = self._map_type(non_null)
                schema["nullable"] = True
                return schema

        mapping = {
            int: {"type": "integer"},
            float: {"type": "number"},
            str: {"type": "string"},
            bool: {"type": "boolean"},
            dict: {"type": "object"},
        }

        return mapping.get(t, {"type": "string"})

    # ----------------------------
    # Pydantic Support
    # ----------------------------
    def _is_pydantic_model(self, t):
        return isinstance(t, type) and issubclass(t, BaseModel)

    def _model_schema(self, model):
        name = model.__name__

        if name not in self.schemas:
            schema = model.model_json_schema(ref_template="#/components/schemas/{model}")
            self.schemas[name] = schema

        return {"$ref": f"#/components/schemas/{name}"}

    # ----------------------------
    # Export
    # ----------------------------
    def save_json(self, path: str):
        with open(path, "w") as f:
            json.dump(self.generate(), f, indent=2)

    def save_yaml(self, path: str):
        if not yaml:
            raise RuntimeError("PyYAML not installed")
        with open(path, "w") as f:
            yaml.dump(self.generate(), f, sort_keys=False)


# ----------------------------
# Example Usage
# ----------------------------
if __name__ == "__main__":
    from pydantic import BaseModel

    api = OpenAPIGenerator("User API", "2.0")

    class User(BaseModel):
        id: int
        name: str
        email: Optional[str]

    @api.route("/users/{user_id}", "GET")
    def get_user(user_id: int) -> User:
        """Get a user"""
        return User(id=user_id, name="test")

    @api.route("/users", "POST")
    def create_user(user: User) -> User:
        """Create a user"""
        return user

    spec = api.generate()
    print(json.dumps(spec, indent=2))

    api.save_json("openapi.json")