# Day 16: Networking & HTTP

**Focus**: Talk to the internet using only stdlib. No `requests`.

## Core Modules

| Module | Use Case |
| --- | --- |
| `urllib.request` | GET/POST, headers, basic auth |
| `urllib.parse` | Build URLs, parse query strings |
| `http.server` | Spin up a local dev server in 1 line |
| `socket` | Low-level TCP/UDP, check if port is open |
| `ipaddress` | Validate and manipulate IPs |

## Programs

| File | Concept | Example |
| --- | --- | --- |
| 01_get.py | GET request | `python 01_get.py https://example.com` |
| 02_headers.py | Response headers | `python 02_headers.py https://httpbin.org/get` |
| 03_status.py | Status code | `python 03_status.py https://google.com` |
| 04_json_api.py | GET JSON | `python 04_json_api.py https://api.github.com` |
| 05_post.py | POST form data | `python 05_post.py https://httpbin.org/post name=ash` |
| 06_download.py | Download file | `python 06_download.py https://example.com/file.zip out.zip` |
| 07_url_parse.py | Parse URL | `python 07_url_parse.py "https://a.com/path?q=1"` |
| 08_url_build.py | Build query | `python 08_url_build.py` |
| 09_port_check.py | Port open test | `python 09_port_check.py google.com 443` |
| 10_ip_info.py | IP classification | `python 10_ip_info.py 192.168.1.1` |
| 11_serve.py | HTTP server | `python 11_serve.py 8000` |
| 12_timeout.py | Request timeout | `python 12_timeout.py https://httpbin.org/delay/5 2` |
| 13_user_agent.py | Custom headers | `python 13_user_agent.py https://httpbin.org/user-agent` |
| 14_head.py | HEAD request | `python 14_head.py https://google.com` |
| 15_resolve.py | DNS lookup | `python 15_resolve.py github.com` |
