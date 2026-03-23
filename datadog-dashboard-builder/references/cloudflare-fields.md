# Cloudflare Log Field Reference for Datadog

When Cloudflare Logpush sends HTTP request logs to Datadog, the field names get a specific
mapping. These are the **correct** Datadog facet names — using the wrong name silently
returns zero results.

## Field Name Mapping

This is the authoritative list. The "Common Wrong Name" column shows what you might
guess (or what Claude's training data might suggest) — don't use those.

| Purpose | Correct Datadog Field | Common Wrong Name(s) |
|---------|----------------------|---------------------|
| Response body size | `@EdgeResponseBodyBytes` | `@EdgeResponseBytes`, `@ResponseBytes` |
| Cache status | `@CacheCacheStatus` | `@CacheStatus`, `@CfCacheStatus` |
| HTTP status code | `@EdgeResponseStatus` | `@StatusCode`, `@ResponseStatus` |
| Request path/URI | `@ClientRequestPath` | `@RequestPath`, `@URI`, `@Path` |
| Request hostname | `@ClientRequestHost` | `@Host`, `@Hostname` |
| Client country | `@ClientCountry` | `@Country`, `@GeoCountry` |
| Client IP | `@ClientIP` | `@IP`, `@RemoteAddr` |
| Request bytes (upload) | `@ClientRequestBytes` | `@RequestBytes` |
| Time to first byte | `@EdgeTimeToFirstByteMs` | `@TTFB`, `@EdgeTTFB`, `@TimeToFirstByte` |
| Origin response time | `@OriginResponseTime` | `@OriginLatency`, `@UpstreamTime` |
| Edge location (PoP) | `@EdgeColoCode` | `@ColoCode`, `@EdgeLocation`, `@PoP` |
| User agent | `@ClientRequestUserAgent` | `@UserAgent`, `@UA` |

## Source Filter

All Cloudflare log queries should start with:
```
source:cloudflare
```

Then scope to a specific host:
```
source:cloudflare @ClientRequestHost:download-r2.pytorch.org
```

## Search Query Syntax

### Exact match
```
@EdgeResponseStatus:404
```

### Numeric range
```
@EdgeResponseStatus:[500 TO 599]
@EdgeResponseStatus:>=400
@EdgeResponseStatus:[400 TO 499]
```

### Wildcard (glob pattern)
```
@ClientRequestPath:*.whl
@ClientRequestPath:*/torch-*.whl
```

### Escaped forward slashes in paths
Forward slashes in path patterns need escaping with `\\`:
```
@ClientRequestPath:*whl\\/cpu*
@ClientRequestPath:\\/libtorch*
```

This is one of the most common gotchas. Without the escape, the pattern may not match.

### OR for multi-value matching
```
@CacheCacheStatus:(hit OR stale OR revalidated)
```

### Combining conditions (AND is implicit via space)
```
@ClientRequestPath:\\/libtorch* @ClientRequestPath:*cu*
```
This matches paths that start with `/libtorch` AND contain `cu`.

## Common Aggregations

| Aggregation | Use Case | Requires `metric` field? |
|-------------|----------|------------------------|
| `count` | Number of requests | No |
| `sum` | Total bytes, total time | Yes |
| `avg` | Average latency, average size | Yes |

## Useful group_by Facets

| Facet | Good For | Suggested Limit |
|-------|----------|----------------|
| `@EdgeResponseStatus` | Status code breakdown | 10 |
| `@CacheCacheStatus` | Cache performance | 10 |
| `@ClientCountry` | Geographic distribution | 10 |
| `@ClientRequestPath` | Top URLs/paths | 25 |
| `@EdgeColoCode` | Edge PoP distribution | 15 |
| `@ClientRequestUserAgent` | Client identification | 15 |
| `@ClientIP` | Top clients / abuse detection | 15 |

## PyTorch-Specific Path Patterns

These patterns are useful for anyone monitoring PyTorch package downloads:

| Pattern | What It Matches |
|---------|----------------|
| `@ClientRequestPath:*.whl` | All Python wheel downloads |
| `@ClientRequestPath:*/torch-*.whl` | Core torch package |
| `@ClientRequestPath:*/torchvision-*.whl` | torchvision package |
| `@ClientRequestPath:*/torchaudio-*.whl` | torchaudio package |
| `@ClientRequestPath:*whl\\/cu*` | All CUDA builds |
| `@ClientRequestPath:*whl\\/cu118*` | CUDA 11.8 specifically |
| `@ClientRequestPath:*whl\\/cu121*` | CUDA 12.1 specifically |
| `@ClientRequestPath:*whl\\/cu124*` | CUDA 12.4 specifically |
| `@ClientRequestPath:*whl\\/cu126*` | CUDA 12.6 specifically |
| `@ClientRequestPath:*whl\\/cpu*` | CPU-only builds |
| `@ClientRequestPath:*whl\\/rocm*` | AMD ROCm builds |
| `@ClientRequestPath:*whl\\/xpu*` | Intel XPU builds |
| `@ClientRequestPath:*linux*_x86_64*.whl` | Linux x86_64 |
| `@ClientRequestPath:*linux*_aarch64*.whl` | Linux ARM64 |
| `@ClientRequestPath:*win_amd64*.whl` | Windows |
| `@ClientRequestPath:*macosx*.whl` | macOS |
| `@ClientRequestPath:\\/libtorch*` | LibTorch (C++ distribution) |

Note the flexible patterns like `*linux*_x86_64*` — these use double wildcards to cover
both older and newer wheel naming conventions where the platform tag position varies.
