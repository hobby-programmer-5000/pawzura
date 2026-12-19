"""Exact hosts with optional path sections and query constraints."""
from collections import Counter, defaultdict
from functools import lru_cache
from ipaddress import ip_address
from pathlib import PureWindowsPath
import re
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit, urlunsplit
from .config import BROWSER_EXECUTABLES, PROTECTED_HELPERS, expand_app_aliases

LOOPBACK_RULE = "127.0.0.1"

INTERNAL_PAGES = {
    "about:blank", "about:newtab", "about:home", "about:privatebrowsing",
    "chrome://newtab", "chrome://new-tab-page", "chrome://welcome",
    "edge://newtab", "edge://welcome", "brave://newtab", "vivaldi://newtab",
    "opera://startpage", "chrome-search://local-ntp/local-ntp.html",
    "chrome://extensions", "edge://extensions", "brave://extensions", "vivaldi://extensions",
    "opera://extensions", "about:addons", "about:debugging",
}

BROWSER_SETTINGS_PAGES = {
    "chrome": ("chrome://settings",),
    "edge": ("edge://settings", "chrome://settings"),
    "firefox": ("about:preferences",),
    "brave": ("brave://settings", "chrome://settings"),
    "opera": ("opera://settings", "chrome://settings"),
    "vivaldi": ("vivaldi://settings", "chrome://settings"),
    "arc": ("chrome://settings",),
    "zen": ("about:preferences",),
    "slimjet": ("chrome://settings",),
}


def allowed_settings_page(url: str, browser: str) -> bool:
    """Known browser settings namespaces only; no arbitrary internal URL prefixes."""
    try:
        if not isinstance(url, str) or re.search(r"[\x00-\x20\x7f\\]", url):
            return False
        parsed = urlsplit(url)
        for address in BROWSER_SETTINGS_PAGES.get(browser, ()):
            base = urlsplit(address)
            if parsed.scheme != base.scheme or parsed.netloc.casefold() != base.netloc:
                continue
            if base.scheme == "about":
                if parsed.path == base.path:
                    return True
            else:
                _path(parsed.path)  # Reject dot/encoded separator tricks.
                return True
    except (ValueError, UnicodeError, TypeError):
        pass
    return False


@lru_cache(maxsize=2048)
def normalize_app(value: str) -> str:
    return PureWindowsPath(value.strip().strip('"')).name.casefold()


@lru_cache(maxsize=256)
def _expanded_app_set(allowed: tuple[str, ...], startup: tuple[str, ...]) -> frozenset[str]:
    return frozenset(expand_app_aliases(list(allowed) + list(startup)))


@lru_cache(maxsize=256)
def _expanded_blocked_set(blocked: tuple[str, ...]) -> frozenset[str]:
    return frozenset(expand_app_aliases(list(blocked)))


def allowed_app(executable: str, config: dict) -> bool:
    norm = normalize_app(executable)
    if norm in BROWSER_EXECUTABLES or norm in PROTECTED_HELPERS:
        return True
    mode = config.get("guard_mode", "whitelist")
    if mode == "blacklist":
        return norm not in _expanded_blocked_set(tuple(config.get("blocked_apps", ())))
    if mode == "mixed":
        if norm in _expanded_blocked_set(tuple(config.get("blocked_apps", ()))):
            return False
        return norm in _expanded_app_set(tuple(config["allowed_apps"]), tuple(config.get("startup_apps", ())))
    return norm in _expanded_app_set(tuple(config["allowed_apps"]), tuple(config.get("startup_apps", ())))


def protected_helper(executable: str) -> bool:
    return normalize_app(executable) in PROTECTED_HELPERS


def is_browser(executable: str) -> bool:
    return normalize_app(executable) in BROWSER_EXECUTABLES


class SiteRuleError(ValueError):
    def __init__(self, code="invalid_url"):
        self.code = code
        super().__init__({
            "invalid_url": "Enter a domain or a complete HTTP(S) URL, including its hostname.",
            "invalid_port": "Enter a valid port between 1 and 65535.",
            "invalid_path": "Use a path without dot segments, backslashes or encoded separators.",
            "invalid_wildcard": "Use * only as a subdomain prefix or a final /* path suffix.",
            "invalid_subdomain": "Use a domain such as example.com to include subdomains; enter IP addresses and localhost individually.",
        }[code])


@lru_cache(maxsize=1024)
def _split_cached(value: str, allow_wildcard: bool):
    return _split_uncached(value, allow_wildcard)


def _split(value: str, allow_wildcard=False):
    if not isinstance(value, str):
        raise SiteRuleError()
    return _split_cached(value, bool(allow_wildcard))


def _split_uncached(value: str, allow_wildcard=False):
    if not isinstance(value, str) or not value.strip() or re.search(r"[\x00-\x20\x7f]", value.strip()):
        raise SiteRuleError()
    value = value.strip()
    # Accept the 0.1.0/0.1.1 serialized wildcard form as well as normal URLs.
    if value.startswith(("*.https://", "*.http://")):
        value = value[2:].replace("://", "://*.", 1)
    if "://" not in value:
        value = "https://" + value
    if "\\" in value or re.search(r"%(?![0-9a-fA-F]{2})", value):
        raise SiteRuleError()
    try:
        parsed = urlsplit(value)
        if parsed.scheme not in ("https", "http") or not parsed.hostname or parsed.username is not None or parsed.password is not None:
            raise SiteRuleError()
        wildcard = allow_wildcard and parsed.hostname.startswith("*.")
        host = parsed.hostname[2:] if wildcard else parsed.hostname
        if "*" in host or "%" in host:
            raise SiteRuleError()
        host = host.encode("idna").decode("ascii").lower()
        # DNS labels or an IPv6 literal; reject malformed host syntax early.
        if ":" not in host and any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", part) for part in host.split(".")):
            raise SiteRuleError()
        try:
            port = parsed.port
        except ValueError as error:
            raise SiteRuleError("invalid_port") from error
        if port == 0:
            raise SiteRuleError("invalid_port")
        port = None if port == {"https": 443, "http": 80}[parsed.scheme] else port
        return parsed, host, port, wildcard
    except (UnicodeError, ValueError) as error:
        if isinstance(error, SiteRuleError):
            raise
        raise SiteRuleError() from error


def _path(path: str) -> str:
    if re.search(r"%(?:2f|5c)", path, re.I):
        raise SiteRuleError("invalid_path")
    decoded = unquote(path, errors="strict")
    if "\\" in decoded or any(part in (".", "..") for part in decoded.split("/")) or re.search(r"[\x00-\x1f\x7f]", decoded):
        raise SiteRuleError("invalid_path")
    return quote(decoded, safe="/:@!$&'()*+,;=-._~").rstrip("/")


def site_rule(value: str) -> str:
    if isinstance(value, str) and value.strip() == LOOPBACK_RULE:
        return LOOPBACK_RULE
    parsed, host, port, wildcard = _split(value, allow_wildcard=True)
    suffix = f":{port}" if port is not None else ""
    host = f"[{host}]" if ":" in host else host
    authority = ("*." if wildcard else "") + host + suffix
    try:
        path = parsed.path[:-2] if parsed.path.endswith("/*") else parsed.path
        if "*" in unquote(path):
            raise SiteRuleError("invalid_wildcard")
        path = _path(path)
        query = urlencode(parse_qsl(parsed.query, keep_blank_values=True, errors="strict"))
    except (UnicodeError, ValueError) as error:
        if isinstance(error, SiteRuleError):
            raise
        raise SiteRuleError() from error
    # Fragments are browser-side navigation, not part of the server URL policy.
    return urlunsplit((parsed.scheme, authority, path, query, ""))


_BAD_PATH = object()


@lru_cache(maxsize=1024)
def _compile_rule(rule: str):
    try:
        base, base_host, base_port, wildcard = _split(site_rule(rule), allow_wildcard=True)
        req_pairs = parse_qsl(base.query, keep_blank_values=True)
        if req_pairs:
            grouped = defaultdict(list)
            for k, v in req_pairs:
                grouped[k].append(v)
            required = tuple((k, Counter(vals)) for k, vals in grouped.items())
        else:
            required = ()
        base_path = base.path
        return (base.scheme, base_host, base_port, wildcard, base_path, base_path + "/" if base_path else "", required)
    except (ValueError, UnicodeError, TypeError):
        return None


@lru_cache(maxsize=128)
def _compile_rule_set(rules_tuple: tuple[str, ...]):
    has_loopback = False
    exact = defaultdict(list)
    wild = defaultdict(list)
    for rule in rules_tuple:
        if rule == LOOPBACK_RULE:
            has_loopback = True
            continue
        compiled = _compile_rule(rule)
        if compiled is None:
            continue
        scheme, base_host, base_port, wildcard, _, _, _ = compiled
        if wildcard:
            wild[(scheme, base_port)].append(compiled)
        else:
            exact[(scheme, base_host, base_port)].append(compiled)
    return (
        has_loopback,
        {k: tuple(v) for k, v in exact.items()},
        {k: tuple(v) for k, v in wild.items()},
    )


def _match_compiled_rule(compiled, parsed, parsed_path_box, actual_query_box, *, raw_path_fallback=False) -> bool:
    _, _, _, _, base_path, base_path_prefix, required = compiled
    if base_path:
        path = parsed_path_box[0]
        if path is None:
            try:
                path = _path(parsed.path)
            except (ValueError, UnicodeError, TypeError):
                # Allow rules fail closed on an unnormalizable path; block rules must still match it.
                path = parsed.path.rstrip("/") if raw_path_fallback else _BAD_PATH
            parsed_path_box[0] = path
        if path is _BAD_PATH or (path != base_path and not path.startswith(base_path_prefix)):
            return False
    if required:
        actual_map = actual_query_box[0]
        if actual_map is None:
            grouped = defaultdict(Counter)
            for k, v in parse_qsl(parsed.query, keep_blank_values=True):
                grouped[k][v] += 1
            actual_map = grouped
            actual_query_box[0] = actual_map
        for key, req_counter in required:
            if actual_map.get(key) != req_counter:
                return False
    return True


def allowed_url(url: str, rules: list[str], *, browser: str | None = None, allow_settings: bool = False) -> bool:
    try:
        if allow_settings is True and allowed_settings_page(url, browser):
            return True
        # Internal new-tab pages are exact matches, never trust arbitrary internal URLs.
        if url.split("#", 1)[0].split("?", 1)[0].rstrip("/") in INTERNAL_PAGES:
            return True
        parsed, host, port, _ = _split(url)
        str_rules = tuple(r for r in rules if isinstance(r, str))
        has_loopback, exact_map, wild_map = _compile_rule_set(str_rules)
        if host == LOOPBACK_RULE and has_loopback and url.lower().startswith(("http://", "https://")):
            return True
        parsed_path_box = [None]
        actual_query_box = [None]
        for compiled in exact_map.get((parsed.scheme, host, port), ()):
            if _match_compiled_rule(compiled, parsed, parsed_path_box, actual_query_box):
                return True
        for compiled in wild_map.get((parsed.scheme, port), ()):
            if host.endswith("." + compiled[1]) and _match_compiled_rule(compiled, parsed, parsed_path_box, actual_query_box):
                return True
    except (ValueError, UnicodeError, TypeError):
        return False
    return False


def _block_candidate(url: str) -> str:
    """Browser-equivalent form of a visited URL for block matching.

    The strict parser rejects forms a browser still loads (userinfo, a trailing-dot host,
    a lone %). Rejecting is safe for allow rules but would let such a URL skip a block rule."""
    parts = urlsplit(url.strip())
    host = (parts.hostname or "").rstrip(".")
    if not host:
        return url
    netloc = f"[{host}]" if ":" in host else host
    if parts.port is not None:
        netloc += f":{parts.port}"
    rebuilt = urlunsplit((parts.scheme, netloc, parts.path, parts.query, ""))
    return re.sub(r"%(?![0-9a-fA-F]{2})", "%25", rebuilt)


def blocked_url(url: str, rules: list[str]) -> bool:
    try:
        str_rules = tuple(r for r in rules if isinstance(r, str))
        if not str_rules:
            return False
        url = _block_candidate(url)
        parsed, host, port, _ = _split(url)
        has_loopback, exact_map, wild_map = _compile_rule_set(str_rules)
        if host == LOOPBACK_RULE and has_loopback and url.lower().startswith(("http://", "https://")):
            return True
        parsed_path_box = [None]
        actual_query_box = [None]
        # A block rule for a domain also covers its subdomains: "youtube.com" must block
        # www.youtube.com, where the browser lands after a redirect. IP literals match exactly.
        try:
            ip_address(host)
            hosts = [host]
        except ValueError:
            labels = host.split(".")
            hosts = [".".join(labels[i:]) for i in range(len(labels))]
        for candidate in hosts:
            for compiled in exact_map.get((parsed.scheme, candidate, port), ()):
                if _match_compiled_rule(compiled, parsed, parsed_path_box, actual_query_box, raw_path_fallback=True):
                    return True
        for compiled in wild_map.get((parsed.scheme, port), ()):
            if host.endswith("." + compiled[1]) and _match_compiled_rule(
                    compiled, parsed, parsed_path_box, actual_query_box, raw_path_fallback=True):
                return True
    except (ValueError, UnicodeError, TypeError):
        pass
    return False


def should_allow_url(url: str, mode: str, allowed_sites: list[str], blocked_sites: list[str],
                     *, browser: str | None = None, allow_settings: bool = False) -> bool:
    if mode == "blacklist":
        if allow_settings is True and allowed_settings_page(url, browser):
            return True
        if url.split("#", 1)[0].split("?", 1)[0].rstrip("/") in INTERNAL_PAGES:
            return True
        return not blocked_url(url, blocked_sites)
    if mode == "mixed":
        if allow_settings is True and allowed_settings_page(url, browser):
            return True
        if url.split("#", 1)[0].split("?", 1)[0].rstrip("/") in INTERNAL_PAGES:
            return True
        if blocked_url(url, blocked_sites):
            return False
        return allowed_url(url, allowed_sites, browser=browser, allow_settings=allow_settings)
    return allowed_url(url, allowed_sites, browser=browser, allow_settings=allow_settings)


def address_rules(value: str, include_subdomains: bool = False) -> list[str]:
    """Expand an explicit UI choice without changing saved-rule matching semantics."""
    normalized = site_rule(value)
    if not include_subdomains:
        return [normalized]
    parsed, host, port, _ = _split(normalized, allow_wildcard=True)
    try:
        ip_address(host)
        is_ip = True
    except ValueError:
        is_ip = False
    if is_ip or "." not in host:
        raise SiteRuleError("invalid_subdomain")
    authority = host + (f":{port}" if port is not None else "")
    return [urlunsplit((parsed.scheme, prefix + authority, parsed.path, parsed.query, ""))
            for prefix in ("", "*.")]
