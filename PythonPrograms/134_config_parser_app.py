import os
import configparser
from pathlib import Path
from typing import Any, Dict, Union
from dataclasses import dataclass, asdict

try:
    import yaml
except ImportError:
    yaml = None

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

@dataclass
class AppConfig:
    """Define your config schema here with type hints and defaults."""
    # App settings
    app_name: str = "MyApp"
    debug: bool = False
    port: int = 8000
    host: str = "127.0.0.1"

    # Database
    db_host: str = "localhost"
    db_port: int = 5432
    db_user: str = "postgres"
    db_password: str = ""
    db_name: str = "mydb"

    # API Keys
    api_key: str = ""
    secret_key: str = ""

    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/app.log"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class ConfigLoader:
    """Loads config from.ini,.yaml,.env files with env var overrides."""

    def __init__(self, config_dir: Union[str, Path] = "."):
        self.config_dir = Path(config_dir)
        self._raw_config: Dict[str, Any] = {}

    def _load_ini(self, filename: str = "config.ini") -> Dict[str, Any]:
        """Load from INI file. Sections are flattened with underscores."""
        path = self.config_dir / filename
        if not path.exists():
            return {}

        parser = configparser.ConfigParser()
        parser.read(path)
        data = {}

        for section in parser.sections():
            for key, val in parser.items(section):
                # Flatten: [database] host -> db_host
                flat_key = f"{section}_{key}" if section!= "DEFAULT" else key
                data[flat_key.lower()] = self._cast_value(val)
        return data

    def _load_yaml(self, filename: str = "config.yaml") -> Dict[str, Any]:
        """Load from YAML file. Nested keys are flattened with underscores."""
        if yaml is None:
            return {}

        path = self.config_dir / filename
        if not path.exists():
            return {}

        with open(path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}

        return self._flatten_dict(raw)

    def _load_env(self, filename: str = ".env") -> Dict[str, Any]:
        """Load from.env file into os.environ, then pull matching keys."""
        path = self.config_dir / filename
        if path.exists() and load_dotenv:
            load_dotenv(path, override=False) # Don't override existing env vars
        return {}

    def _get_env_overrides(self, defaults: Dict[str, Any]) -> Dict[str, Any]:
        """Pull matching env vars for all known config keys."""
        overrides = {}
        for key in defaults.keys():
            env_key = key.upper()
            if env_key in os.environ:
                overrides[key] = self._cast_value(os.environ[env_key])
        return overrides

    def _flatten_dict(self, d: Dict, parent_key: str = "", sep: str = "_") -> Dict:
        """Flatten nested dict: {'db': {'host': 'x'}} -> {'db_host': 'x'}"""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            else:
                items.append((new_key.lower(), v))
        return dict(items)

    def _cast_value(self, val: Any) -> Any:
        """Cast string values to bool, int, float if possible."""
        if not isinstance(val, str):
            return val

        val = val.strip()
        # Boolean
        if val.lower() in ("true", "yes", "1", "on"):
            return True
        if val.lower() in ("false", "no", "0", "off", ""):
            return False
        # None
        if val.lower() in ("none", "null"):
            return None
        # Int
        try:
            if "." not in val:
                return int(val)
        except ValueError:
            pass
        # Float
        try:
            return float(val)
        except ValueError:
            pass
        # String
        return val

    def load(self, ini_file: str = "config.ini",
             yaml_file: str = "config.yaml",
             env_file: str = ".env") -> AppConfig:
        """
        Load config with precedence: ENV >.env >.yaml >.ini > defaults
        """
        # 1. Start with dataclass defaults
        defaults = AppConfig().to_dict()
        merged = defaults.copy()

        # 2. Load.ini and merge
        ini_data = self._load_ini(ini_file)
        merged.update(ini_data)

        # 3. Load.yaml and merge - overrides ini
        yaml_data = self._load_yaml(yaml_file)
        merged.update(yaml_data)

        # 4. Load.env into environment
        self._load_env(env_file)

        # 5. Env vars override everything
        env_overrides = self._get_env_overrides(defaults)
        merged.update(env_overrides)

        self._raw_config = merged
        return AppConfig(**merged)

# Singleton pattern for easy global access
_config_instance: AppConfig = None

def get_config(reload: bool = False, config_dir: str = ".") -> AppConfig:
    """Get global config instance. Loads once unless reload=True."""
    global _config_instance
    if _config_instance is None or reload:
        loader = ConfigLoader(config_dir)
        _config_instance = loader.load()
    return _config_instance

if __name__ == "__main__":
    # Example usage
    config = get_config()
    print("Loaded config:")
    for k, v in config.to_dict().items():
        # Hide secrets when printing
        if "password" in k or "secret" in k or "key" in k:
            v = "***" if v else ""
        print(f" {k}: {v}")