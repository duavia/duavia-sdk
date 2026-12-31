JAVA_METHOD = '    public String @name(Params p) throws IOException, InterruptedException { return send(@args, p); }'
JAVA = r'''
import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.*;
import java.time.Duration;
import java.util.Base64;
import java.util.HashMap;
import java.util.Map;
import java.util.StringJoiner;
import static java.nio.charset.StandardCharsets.UTF_8;

public final class Duavia {
    private final String base, token;
    private final HttpClient http = HttpClient.newHttpClient();

    public static final class Params {
        public final Map<String,String> query = new HashMap<>(), headers = new HashMap<>();
        public String id, idempotencyKey, expectedJson;
        public byte[] body;
        public Params json(String json) { body = json.getBytes(UTF_8); return this; }
    }

    public Duavia(String base, String token) {
        if (!base.matches("https://[a-zA-Z0-9.-]+(:[0-9]+)?/api/?")) throw new IllegalArgumentException("HTTPS API base URL required");
        this.base = base.replaceFirst("/$", "");
        this.token = token;
    }

    private static String encode(String v) { return URLEncoder.encode(v, UTF_8).replace("+", "%20"); }

    private String send(String verb, String path, String key, String media, Params p) throws IOException, InterruptedException {
        if (!key.isEmpty()) path = path.replace("{" + key + "}", encode(p.id));
        var query = new StringJoiner("&");
        p.query.forEach((k,v) -> query.add(encode(k)+"="+encode(v)));
        var url = URI.create(base + path + (query.length() > 0 ? "?" + query : ""));
        var builder = HttpRequest.newBuilder(url).timeout(Duration.ofSeconds(30));
        p.headers.forEach(builder::setHeader);
        builder.setHeader("Authorization", "Bearer " + token);
        if (!verb.equals("GET")) builder.setHeader("Idempotency-Key", p.idempotencyKey);
        if (p.expectedJson != null) builder.setHeader("IXL-Expected",
            Base64.getUrlEncoder().withoutPadding().encodeToString(p.expectedJson.getBytes(UTF_8)));
        if (!media.isEmpty()) builder.setHeader("Content-Type", media);
        var body = media.isEmpty() ? HttpRequest.BodyPublishers.noBody() : HttpRequest.BodyPublishers.ofByteArray(p.body);
        var response = http.send(builder.method(verb, body).build(), HttpResponse.BodyHandlers.ofString(UTF_8));
        if (response.statusCode() >= 300) throw new IOException("HTTP " + response.statusCode() + " " + response.body());
        return response.body();
    }
@methods
}
'''

CS_METHOD = '    public Task<string> @name(Params p, CancellationToken ct = default) => Send(@args, p, ct);'
CSHARP = r'''
#nullable enable
using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

public sealed class Duavia
{
    static readonly HttpClient Http = new(new HttpClientHandler { AllowAutoRedirect = false, UseCookies = false })
        { Timeout = TimeSpan.FromSeconds(30) };
    readonly string endpoint, token;

    public sealed class Params
    {
        public Dictionary<string,string> Query { get; } = new();
        public Dictionary<string,string> Headers { get; } = new();
        public string? Id, IdempotencyKey, ExpectedJson;
        public byte[]? Body;
        public Params Json(string json) { Body = Encoding.UTF8.GetBytes(json); return this; }
    }

    public Duavia(string endpoint, string token)
    {
        var url = new Uri(endpoint.TrimEnd('/'));
        if (url.Scheme != "https" || url.PathAndQuery != "/api" || url.UserInfo.Length > 0 || url.Fragment.Length > 0)
            throw new ArgumentException("HTTPS API base URL required");
        this.endpoint = url.AbsoluteUri;
        this.token = token;
    }

    async Task<string> Send(string verb, string path, string key, string media, Params p, CancellationToken ct)
    {
        if (key.Length > 0) path = path.Replace("{" + key + "}", Uri.EscapeDataString(p.Id ?? throw new ArgumentException(key)));
        if (p.Query.Count > 0) path += "?" + string.Join("&", p.Query.Select(q =>
            Uri.EscapeDataString(q.Key) + "=" + Uri.EscapeDataString(q.Value)));
        using var request = new HttpRequestMessage(new HttpMethod(verb), endpoint + path);
        if (media.Length > 0) {
            request.Content = new ByteArrayContent(p.Body ?? throw new ArgumentException("body"));
            request.Content.Headers.ContentType = new MediaTypeHeaderValue(media);
        }
        foreach (var h in p.Headers)
            if (h.Key.StartsWith("Content-", StringComparison.OrdinalIgnoreCase) && request.Content != null)
                request.Content.Headers.Add(h.Key, h.Value);
            else request.Headers.Add(h.Key, h.Value);
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
        if (verb != "GET") request.Headers.Add("Idempotency-Key", p.IdempotencyKey ?? throw new ArgumentException("idempotencyKey"));
        if (p.ExpectedJson != null)
            request.Headers.Add("IXL-Expected", Convert.ToBase64String(Encoding.UTF8.GetBytes(p.ExpectedJson))
                .TrimEnd('=').Replace('+','-').Replace('/','_'));
        using var response = await Http.SendAsync(request, ct);
        var body = await response.Content.ReadAsStringAsync(ct);
        if (!response.IsSuccessStatusCode) throw new HttpRequestException(body, null, response.StatusCode);
        return body;
    }
@methods
}
'''
