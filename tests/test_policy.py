import unittest
from pawzura.config import defaults
from pawzura.policy import SiteRuleError, address_rules, allowed_app, allowed_url, blocked_url, should_allow_url, site_rule


class PolicyTests(unittest.TestCase):
    def test_trailing_path_wildcards_allow_descendants_with_exact_host(self):
        for rule in ("example.com/*", "https://example.com/*"):
            for path in ("", "/", "/any/depth?x=1#top"):
                self.assertTrue(allowed_url("https://example.com" + path, [rule]))
            for url in ("https://example.com.evil.test/a", "https://sub.example.com/a", "http://example.com/a"):
                self.assertFalse(allowed_url(url, [rule]))
        self.assertTrue(allowed_url("http://example.com/a", ["http://example.com/*"]))
        self.assertTrue(allowed_url("https://sub.example.com/a", ["*.example.com/*"]))
        for path in ("/section", "/section/", "/section/child?x=1"):
            self.assertTrue(allowed_url("https://example.com" + path, ["example.com/section/*"]))
        for path in ("/other", "/section-evil", "/section%2fother"):
            self.assertFalse(allowed_url("https://example.com" + path, ["example.com/section/*"]))
        for rule in ("example.com/sec*", "example.com/*/child", "example.com/sec%2a"):
            with self.assertRaises(ValueError):
                site_rule(rule)

    def test_executable_exact_case_insensitive(self):
        config = defaults()
        self.assertTrue(allowed_app(r"C:\Users\Me\Code.EXE", config))
        self.assertFalse(allowed_app("fake-code.exe", config))
        self.assertFalse(allowed_app("code.exe.malware.exe", config))

    def test_startup_snapshot(self):
        config = defaults()
        config["startup_apps"] = ["helper.exe"]
        self.assertTrue(allowed_app("HELPER.EXE", config))

    def test_codex_display_name_resolves_its_actual_executable(self):
        config = defaults()
        config["allowed_apps"] = ["codex.exe"]
        self.assertTrue(allowed_app(r"C:\Program Files\WindowsApps\OpenAI.Codex_1\app\ChatGPT.exe", config))
        self.assertFalse(allowed_app("fake-chatgpt.exe", config))

    def test_browser_window_is_never_a_native_close_candidate(self):
        config = defaults()
        config["allowed_apps"] = []
        config["startup_apps"] = []
        for name in ("chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "arc.exe"):
            self.assertTrue(allowed_app(name, config), name)

    def test_exact_origin_blocks_lookalikes(self):
        rules = [site_rule("example.com")]
        self.assertTrue(allowed_url("https://example.com/path?q=1", rules))
        for url in ("https://example.com.evil.test", "https://evil-example.com", "https://example.com@evil.test", "http://example.com", "https://sub.example.com", "https://example.com:8443"):
            with self.subTest(url=url):
                self.assertFalse(allowed_url(url, rules))

    def test_explicit_subdomains(self):
        rules = [site_rule("*.example.com")]
        self.assertTrue(allowed_url("https://a.b.example.com/page", rules))
        self.assertTrue(allowed_url("https://a.example.com:443/page", rules))
        self.assertTrue(allowed_url("https://하위.예시.한국/page", [site_rule("*.예시.한국")]))
        self.assertFalse(allowed_url("https://example.com", rules))
        self.assertFalse(allowed_url("http://a.example.com", rules))

    def test_exact_console_and_optional_parent_subdomains(self):
        rules = address_rules("https://console.example.com")
        self.assertEqual(rules, ["https://console.example.com"])
        self.assertTrue(allowed_url("https://console.example.com/dashboard", rules))
        for url in ("https://example.com", "https://login.example.com", "https://a.console.example.com"):
            self.assertFalse(allowed_url(url, rules))
        rules = address_rules("example.com/*", True)
        self.assertEqual(rules, ["https://example.com", "https://*.example.com"])
        for host in ("example.com", "console.example.com", "login.example.com", "a.b.example.com"):
            self.assertTrue(allowed_url(f"https://{host}/dashboard?q=1", rules))
        for url in ("https://example.com.evil.test", "https://notexample.com", "http://console.example.com", "https://console.example.com:8443"):
            self.assertFalse(allowed_url(url, rules))

    def test_subdomain_expansion_preserves_scope_and_never_guesses_parent(self):
        rules = address_rules("https://console.example.com:8443/team/*?view=work#top", True)
        for host in ("console.example.com", "a.console.example.com"):
            self.assertTrue(allowed_url(f"https://{host}:8443/team/project?view=work", rules))
        for url in ("https://login.example.com:8443/team?view=work", "https://example.com:8443/team?view=work", "https://console.example.com:8443/other?view=work", "https://console.example.com:8443/team?view=play", "https://a.console.example.com/team?view=work"):
            self.assertFalse(allowed_url(url, rules))
        self.assertEqual(address_rules("*.example.com", False), ["https://*.example.com"])
        self.assertEqual(address_rules("*.example.com", True), ["https://example.com", "https://*.example.com"])
        self.assertTrue(allowed_url("https://하위.예시.한국/구역/다음", address_rules("예시.한국/구역/*", True)))
        for host in ("127.0.0.1", "[::1]", "localhost"):
            with self.assertRaises(SiteRuleError) as caught:
                address_rules("http://" + host, True)
            self.assertEqual(caught.exception.code, "invalid_subdomain")
            self.assertEqual(len(address_rules("http://" + host)), 1)

    def test_internal_defaults_are_narrow(self):
        for url in ("chrome://newtab/", "edge://newtab", "about:blank", "about:newtab", "about:home"):
            self.assertTrue(allowed_url(url, []), url)
        for url in ("chrome://settings", "file:///secret", "javascript:alert(1)", "https://www.google.com", "about:blank.evil"):
            self.assertFalse(allowed_url(url, []), url)

    def test_extension_setup_pages_remain_available_without_allowing_settings_or_websites(self):
        for url in ("chrome://extensions/", "chrome://extensions/?id=example", "edge://extensions/", "about:addons", "about:debugging#/runtime/this-firefox"):
            self.assertTrue(allowed_url(url, []), url)
        for url in ("chrome://settings", "chrome://extensions.evil", "https://extensions.example"):
            self.assertFalse(allowed_url(url, []), url)

    def test_idn_and_ports(self):
        self.assertEqual(site_rule("https://EXAMPLE.COM:443/"), "https://example.com")
        self.assertTrue(allowed_url("https://example.com:443/path", ["https://example.com"]))
        self.assertTrue(allowed_url("https://예시.한국/", [site_rule("예시.한국")]))
        self.assertTrue(allowed_url("http://[::1]:8080/", [site_rule("http://[::1]:8080")]))

    def test_bad_rules_and_urls(self):
        for rule in ("", "http://", "https://", "ftp://example.com", "https://user@example.com", "https://example.com:bad"):
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                site_rule(rule)
        self.assertFalse(allowed_url("https://example.com:bad/", []))

    def test_pasted_path_rules_allow_a_section_not_sibling_names(self):
        rules = [site_rule("example.com/my-account")]
        self.assertEqual(rules, ["https://example.com/my-account"])
        for url in ("https://example.com/my-account", "https://example.com/my-account/", "https://example.com/my-account/project?tab=code"):
            self.assertTrue(allowed_url(url, rules), url)
        for url in ("https://example.com/other-account", "https://example.com/my-account-evil", "https://example.com/", "https://example.com/My-account"):
            self.assertFalse(allowed_url(url, rules), url)

    def test_query_rules_accept_extra_keys_but_require_exact_constrained_values(self):
        rule = site_rule("example.com/ko?viewMode=svod")
        self.assertTrue(allowed_url("https://example.com/ko?viewMode=svod&utm_source=test", [rule]))
        for query in ("", "?viewMode=live", "?viewMode=svod&viewMode=live", "?viewMode=svod&viewMode=svod"):
            self.assertFalse(allowed_url("https://example.com/ko" + query, [rule]), query)

    def test_full_http_and_https_addresses(self):
        for scheme in ("http", "https"):
            rule = site_rule(f"{scheme}://example.com/personal/home")
            self.assertTrue(allowed_url(f"{scheme}://example.com/personal/home/classes", [rule]))
        self.assertFalse(allowed_url("http://example.com/personal/home", [site_rule("example.com/personal/home")]))

    def test_wildcards_have_readable_form_and_keep_legacy_compatibility(self):
        self.assertEqual(site_rule("*.example.com/help"), "https://*.example.com/help")
        self.assertEqual(site_rule("*.https://example.com/help"), "https://*.example.com/help")
        self.assertTrue(allowed_url("https://a.example.com/help/topic", ["*.https://example.com/help"]))
        self.assertTrue(allowed_url("http://a.example.com/help", ["http://*.example.com/help"]))
        self.assertFalse(allowed_url("https://example.com/help", ["https://*.example.com/help"]))

    def test_fragment_is_ignored_and_unicode_paths_are_normalized(self):
        self.assertEqual(site_rule("example.com/path#section"), "https://example.com/path")
        self.assertTrue(allowed_url("https://example.com/한글/lesson#top", [site_rule("example.com/한글")]))
        self.assertTrue(allowed_url("https://example.com/%ED%95%9C%EA%B8%80", [site_rule("example.com/한글")]))

    def test_path_scope_rejects_ambiguous_encodings(self):
        for path in ("/a/../b", "/a/%2e%2e/b", "/a%2fb", "/a%5cb", "/a\\b"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                site_rule("https://example.com" + path)
        self.assertFalse(allowed_url("https://example.com/allowed/../other", [site_rule("example.com/allowed")]))
        self.assertFalse(allowed_url("https://example.com/allowed%2Fother", [site_rule("example.com/allowed")]))

    def test_one_bad_saved_entry_does_not_hide_later_valid_rules(self):
        self.assertTrue(allowed_url("https://example.com/path", ["https://", "https://example.com/path"]))

    def test_blacklist_mode_allows_unlisted_apps(self):
        config = defaults()
        config["guard_mode"] = "blacklist"
        config["blocked_apps"] = ["distraction.exe"]
        self.assertTrue(allowed_app("any-work-tool.exe", config))
        self.assertFalse(allowed_app("distraction.exe", config))
        self.assertFalse(allowed_app("DISTRACTION.EXE", config))

    def test_whitelist_mode_blocks_unlisted_apps(self):
        config = defaults()
        config["guard_mode"] = "whitelist"
        self.assertTrue(allowed_app("code.exe", config))
        self.assertFalse(allowed_app("unknown-app.exe", config))

    def test_mixed_mode_blocked_overrides_allowed_and_unlisted_blocked(self):
        config = defaults()
        config["guard_mode"] = "mixed"
        config["blocked_apps"] = ["distraction.exe"]
        config["allowed_apps"] = ["distraction.exe", "code.exe"]
        self.assertFalse(allowed_app("distraction.exe", config))
        self.assertTrue(allowed_app("code.exe", config))
        self.assertFalse(allowed_app("random-tool.exe", config))

    def test_browsers_and_helpers_always_allowed_in_all_modes(self):
        for mode in ("whitelist", "blacklist", "mixed"):
            config = defaults()
            config["guard_mode"] = mode
            config["blocked_apps"] = ["chrome.exe", "msedge.exe"]
            self.assertTrue(allowed_app("chrome.exe", config))
            self.assertTrue(allowed_app("msedge.exe", config))

    def test_blocked_url_matches_rules(self):
        self.assertTrue(blocked_url("https://distraction.com/feed", ["distraction.com"]))
        self.assertFalse(blocked_url("https://work.example.com", ["distraction.com"]))
        self.assertTrue(blocked_url("https://sub.distraction.com", ["*.distraction.com"]))
        self.assertFalse(blocked_url("https://work.com", []))

    def test_block_rule_for_a_domain_covers_its_subdomains(self):
        # Browsers land on www.youtube.com after opening youtube.com.
        for url in ("https://www.youtube.com/watch?v=abc", "https://m.youtube.com/", "https://youtube.com/"):
            with self.subTest(url=url):
                self.assertTrue(blocked_url(url, ["youtube.com"]))
                self.assertFalse(should_allow_url(url, "blacklist", [], ["https://youtube.com"]))
                self.assertFalse(should_allow_url(url, "mixed", [url], ["youtube.com"]))
        self.assertTrue(blocked_url("https://www.reddit.com/r/games/top", ["reddit.com/r/games"]))
        self.assertFalse(blocked_url("https://www.reddit.com/r/other", ["reddit.com/r/games"]))
        for url in ("https://notyoutube.com/", "https://youtube.com.evil.test/", "https://youtube.co/"):
            with self.subTest(url=url):
                self.assertFalse(blocked_url(url, ["youtube.com"]))
        # A rule for a subdomain does not reach its parent domain or siblings.
        self.assertFalse(blocked_url("https://youtube.com/", ["www.youtube.com"]))
        self.assertFalse(blocked_url("https://m.youtube.com/", ["www.youtube.com"]))
        # IP rules stay exact; allow rules keep exact hosts.
        self.assertFalse(blocked_url("http://10.0.0.1/", ["http://0.0.1"]))
        self.assertFalse(allowed_url("https://www.work.com/", ["work.com"]))

    def test_should_allow_url_blacklist_mode(self):
        blocked = ["https://distraction.com"]
        self.assertFalse(should_allow_url("https://distraction.com", "blacklist", [], blocked))
        self.assertTrue(should_allow_url("https://work.com", "blacklist", [], blocked))

    def test_should_allow_url_mixed_mode(self):
        allowed = ["https://work.com"]
        blocked = ["https://distraction.com"]
        self.assertFalse(should_allow_url("https://distraction.com", "mixed", allowed, blocked))
        self.assertTrue(should_allow_url("https://work.com", "mixed", allowed, blocked))
        self.assertFalse(should_allow_url("https://other.com", "mixed", allowed, blocked))

    def test_should_allow_url_whitelist_mode(self):
        allowed = ["https://work.com"]
        self.assertTrue(should_allow_url("https://work.com", "whitelist", allowed, []))
        self.assertFalse(should_allow_url("https://other.com", "whitelist", allowed, []))

    def test_internal_pages_allowed_in_all_url_modes(self):
        for mode in ("whitelist", "blacklist", "mixed"):
            self.assertTrue(should_allow_url("chrome://newtab", mode, [], []))
            self.assertTrue(should_allow_url("about:blank", mode, [], []))

    def test_block_rules_match_urls_the_strict_parser_rejects(self):
        # Browsers load these forms; a parse failure must not turn a blocked site into an allowed one.
        for url in ("https://distraction.com./watch", "https://distraction.com/?q=%zz",
                    "https://user@distraction.com/", "https://user:pw@distraction.com./"):
            with self.subTest(url=url):
                self.assertTrue(blocked_url(url, ["distraction.com"]))
                self.assertFalse(should_allow_url(url, "blacklist", [], ["distraction.com"]))
        self.assertTrue(blocked_url("https://reddit.com/r/games/a%2Fb", ["reddit.com/r/games"]))

    def test_block_rule_normalization_does_not_widen_matches(self):
        for url in ("https://distraction.com.evil.test/", "https://notdistraction.com/",
                    "https://distraction.com@evil.test/"):
            with self.subTest(url=url):
                self.assertFalse(blocked_url(url, ["distraction.com"]))
        self.assertFalse(blocked_url("https://reddit.com/r/gamesx", ["reddit.com/r/games"]))
        self.assertFalse(blocked_url("https://reddit.com/r/other%2Fgames", ["reddit.com/r/games"]))
        # Allow rules keep failing closed on the same forms.
        self.assertFalse(allowed_url("https://work.com./", ["work.com"]))
        self.assertFalse(allowed_url("https://user@work.com/", ["work.com"]))


if __name__ == "__main__":
    unittest.main()
