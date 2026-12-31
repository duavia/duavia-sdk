import json
import re
from . import sdk_dynamic, sdk_static

LANGUAGES = {
    "python": ("duavia.py", sdk_dynamic.PYTHON, sdk_dynamic.PY_METHOD),
    "php": ("Duavia.php", sdk_dynamic.PHP, sdk_dynamic.PHP_METHOD),
    "js": ("duavia.mjs", sdk_dynamic.JAVASCRIPT, sdk_dynamic.JS_METHOD),
    "java": ("Duavia.java", sdk_static.JAVA, sdk_static.JAVA_METHOD),
    "csharp": ("Duavia.cs", sdk_static.CSHARP, sdk_static.CS_METHOD),
}


def generate(spec, language):
    filename, template, method = LANGUAGES[language]
    methods = []
    used = set()
    for path, operations in sorted(spec["paths"].items()):
        if not re.fullmatch(r"/[A-Za-z0-9_./{}-]+", path) or ".." in path or "//" in path:
            raise ValueError("invalid-path")
        for verb, operation in sorted(operations.items()):
            if verb not in ("get", "post", "put", "patch", "delete"):
                continue
            operation_id = operation["operationId"]
            if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_.]*", operation_id):
                raise ValueError("invalid-operation")
            name = "api_" + operation_id.replace(".", "_")
            while name.lower() in used:
                name += "_"
            used.add(name.lower())
            parts = re.findall(r"{(\w+)}", path)
            key = parts[0] if parts else ""
            if key not in ("external_id", "request_id", "batch_id", "") or len(parts) > 1:
                raise ValueError("invalid-path-key")
            media = next(iter(operation.get("requestBody", {}).get("content", {})), "")
            if media and not re.fullmatch(r"[A-Za-z0-9.+/-]+", media):
                raise ValueError("invalid-media")
            args = ", ".join(json.dumps(value) for value in (verb.upper(), path, key, media))
            methods.append(method.replace("@name", name).replace("@args", args))
    return filename, template.replace("@methods", "\n".join(methods)).strip() + "\n"
