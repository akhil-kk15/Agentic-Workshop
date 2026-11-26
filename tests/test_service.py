import unittest

from app import analyzer, service
from app.store import Store


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()

    def test_list_shows_only_my_repositories(self):
        names = [repo["name"] for repo in service.list_repositories(self.store, "alice")]
        self.assertEqual(names, ["payments-api", "web-portal"])

    def test_unknown_user_is_rejected(self):
        with self.assertRaises(service.Unauthorized):
            service.list_repositories(self.store, "mallory")

    def test_cannot_open_someone_elses_repository(self):
        with self.assertRaises(service.Forbidden):
            service.get_repository(self.store, "bob", 1)

    def test_missing_repository(self):
        with self.assertRaises(service.NotFound):
            service.get_repository(self.store, "alice", 999)

    def test_registration_matches_exact_urls_across_all_users(self):
        seed_url = self.store.repositories[1]["url"]
        with self.assertRaises(service.Invalid):
            service.register_repository(self.store, "bob", {"name": "duplicate demo", "url": seed_url})

        body = {"name": "payments", "url": seed_url + "/", "description": "A short description"}
        repo = service.register_repository(self.store, "bob", body)
        self.assertEqual(repo["id"], 5)
        self.assertEqual(repo["url"], body["url"])
        details = service.get_repository(self.store, "bob", repo["id"])
        self.assertEqual(details["description"], body["description"])

        with self.assertRaises(service.Invalid):
            service.register_repository(self.store, "chen", body)
        self.assertEqual(len(self.store.repositories), 5)

    def test_registration_rejects_invalid_url_values(self):
        for url in (42, "https://", "https://:8080/path", "https://host:70000/path", "https://a b/path"):
            with self.subTest(url=url), self.assertRaises(service.Invalid):
                service.register_repository(self.store, "alice", {"name": "project", "url": url})
        self.assertEqual(self.store.next_id, 5)

    def test_scan_updates_time_and_analysis(self):
        before = service.get_repository(self.store, "alice", 1)["last_scanned_at"]
        analysis = service.scan_repository(self.store, "alice", 1)
        after = service.get_repository(self.store, "alice", 1)["last_scanned_at"]
        self.assertNotEqual(before, after)
        self.assertEqual(analysis["scanned_at"], after)

    def test_analysis_is_stable_for_the_same_url(self):
        repo = self.store.repositories[1]
        first = analyzer.analyze(repo, "2026-01-01T00:00:00Z")
        second = analyzer.analyze(repo, "2026-01-01T00:00:00Z")
        self.assertEqual(first, second)
        self.assertEqual(sum(first["languages"].values()), 100)


if __name__ == "__main__":
    unittest.main()
