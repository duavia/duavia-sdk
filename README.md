# Duavia OpenAPI client generator for Python, JavaScript, PHP, Java and C#

Generate an API client from the OpenAPI contract for a Duavia partner connection. Each SDK includes only the operations available to that connection when Duavia issued the contract. Duavia checks permissions on every API request.

Download the contract with an authenticated request to `GET /api/openapi.json` or generate a client directly from the partner portal.

```powershell
python -m duavia_sdk openapi.json python --out clients
```

Choose `python`, `js`, `php`, `java` or `csharp`. The generator uses Python 3.10+ and the standard library. The generated clients target Python 3.10+, Node 20+, PHP 7.4+ with cURL, Java 11+ or .NET 6+. Supply an HTTPS URL ending in /api and the connection bearer token at runtime.

```python
import os
from duavia import Duavia

api = Duavia(os.environ["DUAVIA_API"], os.environ["DUAVIA_TOKEN"])
print(api.api_contract()["info"]["title"])
```

Method names start with `api_` and replace dots in the operation ID with underscores. In Python use keyword parameters. In PHP or JS pass an associative array or object. Use the contract's path parameter name for the identifier, `query` for pagination and filters, `body` for the request document, `expected` for the delete precondition and `idempotency_key` for a write. Reuse that key only for retries of the same command. Supply signature headers separately in `headers` and the exact signed bytes for a webhook.

Java and C# take a Duavia.Params instance and return response text. Use id, query, body, expectedJson, headers and idempotencyKey in Java and their PascalCase equivalents in C#. Pass JSON strings for structured query parameters. After a 202 response, use `api_requestStatus` with the returned request ID to check completion.

The generator modules are shared with the [Duavia runtime](https://github.com/duavia/duavia-php/tree/main/runtime/duavia).
