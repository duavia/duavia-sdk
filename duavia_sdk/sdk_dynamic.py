PY_METHOD = '''    def @name(self, **params):
        return self._call(@args, **params)
'''

PYTHON = r'''
import base64
import http.client
import json
from urllib.parse import quote, urlencode, urlsplit


class Duavia:
    def __init__(self, base, token):
        self.base = urlsplit(base.rstrip('/'))
        if self.base.scheme != "https" or self.base.path != "/api" or self.base.username or self.base.query or self.base.fragment:
            raise ValueError("HTTPS API base URL required")
        self.token = token

    def _call(self, verb, path, key, media, *, body=None, idempotency_key=None, query=None, expected=None, headers=None, **ids):
        if key:
            path = path.replace("{" + key + "}", quote(str(ids[key]), safe=""))
        if query:
            path += "?" + urlencode({k: json.dumps(v) if isinstance(v, (list, dict)) else v for k,v in query.items()})
        h = dict(headers or {})
        h["Authorization"] = "Bearer " + self.token
        if verb != "GET":
            if not idempotency_key:
                raise ValueError("idempotency_key")
            h["Idempotency-Key"] = idempotency_key
        if expected is not None:
            h["IXL-Expected"] = base64.urlsafe_b64encode(json.dumps(expected).encode()).decode().rstrip("=")
        if media:
            h["Content-Type"] = media
            if body is None:
                raise ValueError("body")
            if not isinstance(body, bytes):
                body = (body if isinstance(body, str) else json.dumps(body)).encode()
        conn = http.client.HTTPSConnection(self.base.hostname, self.base.port, timeout=30)
        try:
            conn.request(verb, self.base.path + path, body=body, headers=h)
            response = conn.getresponse()
            raw = response.read()
            if response.status >= 300:
                raise RuntimeError(response.status, raw)
            return json.loads(raw)
        finally:
            conn.close()

@methods
'''

JS_METHOD = '  @name(params = {}) { return this.#call(@args, params) }'
JAVASCRIPT = r'''
export class Duavia {
  #base
  #token
  constructor(base, token) {
    const url = new URL(base)
    if (url.protocol !== 'https:' || url.pathname.replace(/\/$/, '') !== '/api' || url.username || url.search || url.hash)
      throw new Error('HTTPS API base URL required')
    this.#base = url.origin + '/api'
    this.#token = token
  }
  async #call(method, path, key, media, params) {
    if (key && params[key] == null) throw new Error(key)
    const url = new URL(this.#base + (key ? path.replace('{'+key+'}', encodeURIComponent(params[key])) : path))
    for (const [k,v] of Object.entries(params.query || {}))
      url.searchParams.set(k, typeof v === 'object' ? JSON.stringify(v) : v)
    const headers = new Headers(params.headers)
    headers.set('Authorization', 'Bearer ' + this.#token)
    if (method !== 'GET') {
      if (!params.idempotency_key) throw new Error('idempotency_key')
      headers.set('Idempotency-Key', params.idempotency_key)
    }
    if (params.expected != null) {
      const bytes = new TextEncoder().encode(JSON.stringify(params.expected))
      let binary = ''
      for (const byte of bytes) binary += String.fromCharCode(byte)
      headers.set('IXL-Expected', btoa(binary).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,''))
    }
    let body = params.body
    if (media) {
      if (body == null) throw new Error('body')
      headers.set('Content-Type', media)
      if (typeof body !== 'string' && !ArrayBuffer.isView(body) && !(body instanceof ArrayBuffer)) body = JSON.stringify(body)
    }
    const result = await fetch(url, {method, headers, body, redirect:'error', signal:AbortSignal.timeout(30000)})
    if (!result.ok) throw Object.assign(new Error(await result.text()), {status:result.status})
    return result.json()
  }
@methods
}
'''

PHP_METHOD = '    public function @name(array $params = []) { return $this->call(@args, $params); }'
PHP = r'''
<?php
final class Duavia
{
    private $base, $token;

    public function __construct(string $base, string $token)
    {
        $base = rtrim($base, '/');
        if (!preg_match('~^https://[a-zA-Z0-9.-]+(?::[0-9]+)?/api$~D', $base)) throw new InvalidArgumentException('HTTPS API base URL required');
        $this->base = $base;
        $this->token = $token;
    }

    private function call($verb, $path, $key, $media, array $p)
    {
        if ($key !== '') {
            if (!isset($p[$key])) throw new InvalidArgumentException($key);
            $path = str_replace('{'.$key.'}', rawurlencode((string)$p[$key]), $path);
        }
        $query = $p['query'] ?? [];
        foreach ($query as $k => $v)
            if (!is_scalar($v)) $query[$k] = json_encode($v, JSON_THROW_ON_ERROR);
        if ($query) $path .= '?'.http_build_query($query, '', '&', PHP_QUERY_RFC3986);
        $headers = ['Authorization: Bearer '.$this->token];
        if ($verb !== 'GET') {
            if (!isset($p['idempotency_key'])) throw new InvalidArgumentException('idempotency_key');
            $headers[] = 'Idempotency-Key: '.$p['idempotency_key'];
        }
        if (isset($p['expected']))
            $headers[] = 'IXL-Expected: '.rtrim(strtr(base64_encode(json_encode($p['expected'], JSON_THROW_ON_ERROR)), '+/', '-_'), '=');
        foreach ($p['headers'] ?? [] as $k => $v) $headers[] = $k.': '.$v;
        $ch = curl_init($this->base.$path);
        if ($media !== '') {
            if (!isset($p['body'])) throw new InvalidArgumentException('body');
            $headers[] = 'Content-Type: '.$media;
            curl_setopt($ch, CURLOPT_POSTFIELDS, is_string($p['body']) ? $p['body'] : json_encode($p['body'], JSON_THROW_ON_ERROR));
        }
        foreach ($headers as $h)
            if (strpbrk($h, "\r\n") !== false) throw new InvalidArgumentException('header');
        curl_setopt_array($ch, [CURLOPT_HTTPHEADER=>$headers, CURLOPT_CUSTOMREQUEST=>$verb, CURLOPT_TIMEOUT=>30, CURLOPT_RETURNTRANSFER=>true]);
        $raw = curl_exec($ch);
        $status = curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
        if ($raw === false) throw new RuntimeException(curl_error($ch));
        if ($status >= 300) throw new RuntimeException($raw, $status);
        return json_decode($raw, true, 256, JSON_THROW_ON_ERROR);
    }
@methods
}
'''
