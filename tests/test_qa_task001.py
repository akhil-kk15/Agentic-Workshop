import json
import threading
import unittest
import urllib.error
import urllib.request

from app.server import RegistryServer

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class QaTask001Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = RegistryServer(("127.0.0.1", 0), quiet=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.server.store.reset()

    def call(self, method, path, user=None, body=None):
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(self.base + path, data=data, method=method)
        if user is not None:
            request.add_header("X-User", user)
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with OPENER.open(request, timeout=5) as response:
                return response.status, json.loads(response.read() or b"null")
        except urllib.error.HTTPError as error:
            with error:
                return error.code, json.loads(error.read() or b"null")

    def test_ac1_known_caller_registers_repository_and_lists_it(self):
        payload = {"name": "qa-service", "url": "https://github.com/example-org/qa-service"}
        status, created = self.call("POST", "/repositories", user="chen", body=payload)
        self.assertEqual(status, 201)
        self.assertEqual(created["name"], "qa-service")
        self.assertEqual(created["url"], "https://github.com/example-org/qa-service")
        self.assertEqual(created["owner"], "chen")
        self.assertIn("id", created)

        list_status, chen_repos = self.call("GET", "/repositories", user="chen")
        self.assertEqual(list_status, 200)
        self.assertIn(created["id"], [r["id"] for r in chen_repos])

        _, alice_repos = self.call("GET", "/repositories", user="alice")
        self.assertNotIn(created["id"], [r["id"] for r in alice_repos])

    def test_ac2_optional_description_omitted_and_provided(self):
        status_no_desc, repo_no_desc = self.call(
            "POST",
            "/repositories",
            user="alice",
            body={"name": "no-desc-repo", "url": "https://github.com/example-org/no-desc-repo"},
        )
        self.assertEqual(status_no_desc, 201)
        detail_status_1, detail_1 = self.call("GET", f"/repositories/{repo_no_desc['id']}", user="alice")
        self.assertEqual(detail_status_1, 200)
        self.assertEqual(detail_1.get("description", ""), "")

        status_with_desc, repo_with_desc = self.call(
            "POST",
            "/repositories",
            user="alice",
            body={
                "name": "desc-repo",
                "url": "https://github.com/example-org/desc-repo",
                "description": "QA verified repository description",
            },
        )
        self.assertEqual(status_with_desc, 201)
        self.assertEqual(repo_with_desc["description"], "QA verified repository description")
        detail_status_2, detail_2 = self.call("GET", f"/repositories/{repo_with_desc['id']}", user="alice")
        self.assertEqual(detail_status_2, 200)
        self.assertEqual(detail_2["description"], "QA verified repository description")

    def test_ac3_analysis_available_immediately_without_scan(self):
        status, created = self.call(
            "POST",
            "/repositories",
            user="bob",
            body={"name": "instant-analysis", "url": "https://github.com/example-org/instant-analysis"},
        )
        self.assertEqual(status, 201)

        analysis_status, analysis = self.call("GET", f"/repositories/{created['id']}/analysis", user="bob")
        self.assertEqual(analysis_status, 200)
        self.assertEqual(analysis["repository_id"], created["id"])
        for required_key in (
            "scanned_at",
            "languages",
            "files",
            "lines_of_code",
            "open_findings",
            "health_score",
            "contributors",
            "summary",
        ):
            self.assertIn(required_key, analysis)

    def test_ac4_missing_name_or_url_returns_400_and_creates_nothing(self):
        before_count = len(self.server.store.repositories)
        missing_cases = [
            {"url": "https://github.com/example-org/missing-name"},
            {"name": "", "url": "https://github.com/example-org/blank-name"},
            {"name": "   ", "url": "https://github.com/example-org/whitespace-name"},
            {"name": "missing-url"},
            {"name": "empty-url", "url": ""},
            {},
        ]
        for body in missing_cases:
            with self.subTest(body=body):
                status, payload = self.call("POST", "/repositories", user="alice", body=body)
                self.assertEqual(status, 400)
                self.assertIn("error", payload)
        self.assertEqual(len(self.server.store.repositories), before_count)

    def test_ac5_url_scheme_and_format_validation_including_self_hosted(self):
        valid_urls = [
            "http://git.corp.local/team/repo-a",
            "https://code.internal.example:8443/org/repo-b",
        ]
        for idx, url in enumerate(valid_urls):
            with self.subTest(valid_url=url):
                status, created = self.call(
                    "POST",
                    "/repositories",
                    user="alice",
                    body={"name": f"valid-{idx}", "url": url},
                )
                self.assertEqual(status, 201)
                self.assertEqual(created["url"], url)

        before_invalid = len(self.server.store.repositories)
        invalid_urls = [
            "ssh://git@github.com/example-org/repo",
            "git://github.com/example-org/repo.git",
            "ftp://files.example.com/repo",
            "not-a-url",
            "http://",
            "https:///missing-host",
            "https://github.com/example org/space-in-url",
        ]
        for url in invalid_urls:
            with self.subTest(invalid_url=url):
                status, _ = self.call(
                    "POST",
                    "/repositories",
                    user="alice",
                    body={"name": "bad-url", "url": url},
                )
                self.assertEqual(status, 400)
        self.assertEqual(len(self.server.store.repositories), before_invalid)

    def test_ac6_exact_duplicate_url_rejected_across_users_and_distinct_string_allowed(self):
        before_count = len(self.server.store.repositories)
        # Demo repo 1 belongs to alice: https://github.com/example-org/payments-api
        dup_demo_status, _ = self.call(
            "POST",
            "/repositories",
            user="bob",
            body={"name": "payments-copy", "url": "https://github.com/example-org/payments-api"},
        )
        self.assertEqual(dup_demo_status, 400)
        self.assertEqual(len(self.server.store.repositories), before_count)

        # Register a new URL as alice, then attempt exact duplicate as Alice and as Chen
        first_status, _ = self.call(
            "POST",
            "/repositories",
            user="alice",
            body={"name": "shared-url", "url": "https://git.example.com/team/shared"},
        )
        self.assertEqual(first_status, 201)
        self.assertEqual(len(self.server.store.repositories), before_count + 1)

        same_user_dup, _ = self.call(
            "POST",
            "/repositories",
            user="alice",
            body={"name": "shared-url-2", "url": "https://git.example.com/team/shared"},
        )
        self.assertEqual(same_user_dup, 400)

        other_user_dup, _ = self.call(
            "POST",
            "/repositories",
            user="chen",
            body={"name": "shared-url-3", "url": "https://git.example.com/team/shared"},
        )
        self.assertEqual(other_user_dup, 400)
        self.assertEqual(len(self.server.store.repositories), before_count + 1)

        # Distinct URL string pointing to the same repo is eligible
        distinct_status, _ = self.call(
            "POST",
            "/repositories",
            user="chen",
            body={"name": "shared-url-git", "url": "https://git.example.com/team/shared.git"},
        )
        self.assertEqual(distinct_status, 201)
        self.assertEqual(len(self.server.store.repositories), before_count + 2)

    def test_other_wrong_input_non_object_body_and_unknown_user(self):
        before_count = len(self.server.store.repositories)
        status_list, _ = self.call("POST", "/repositories", user="alice", body=["not", "an", "object"])
        self.assertEqual(status_list, 400)

        status_bad_desc, _ = self.call(
            "POST",
            "/repositories",
            user="alice",
            body={"name": "bad-desc", "url": "https://github.com/example-org/bad-desc", "description": 123},
        )
        self.assertEqual(status_bad_desc, 400)

        status_unknown_user, _ = self.call(
            "POST",
            "/repositories",
            user="intruder",
            body={"name": "intruder-repo", "url": "https://github.com/example-org/intruder"},
        )
        self.assertEqual(status_unknown_user, 401)
        self.assertEqual(len(self.server.store.repositories), before_count)

    def test_existing_behavior_before_change(self):
        self.assertEqual(self.call("GET", "/health"), (200, {"status": "ok"}))
        status_repo, repo1 = self.call("GET", "/repositories/1", user="alice")
        self.assertEqual(status_repo, 200)
        self.assertEqual(repo1["name"], "payments-api")
        self.assertEqual(self.call("GET", "/repositories/1", user="bob")[0], 403)
        status_scan, scan_result = self.call("POST", "/repositories/1/scan", user="alice")
        self.assertEqual(status_scan, 200)
        self.assertEqual(scan_result["repository_id"], 1)


if __name__ == "__main__":
    unittest.main()
