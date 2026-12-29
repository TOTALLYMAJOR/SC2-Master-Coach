"""Offline player guide delivery. No game, external network or private replay required."""
from html.parser import HTMLParser
from pathlib import Path
from unittest import TestCase

from app import app


STATIC = Path(__file__).resolve().parents[1] / "static"
HELP = "/master-intel/help/"


class Contents(HTMLParser):
    def __init__(self):
        super().__init__()
        self.topics = []
        self.links = []
        self.images = []
        self.routes = []
        self.assets = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "article":
            self.topics.append(attr["id"])
            self.routes.extend(attr.get("data-routes", "").split())
        elif tag == "a":
            self.links.append(attr["href"])
        elif tag == "img":
            self.images.append(attr["alt"])
            self.assets.append(attr["src"])
        elif tag == "link":
            self.assets.append(attr["href"])


class PlayerGuideTests(TestCase):
    def test_offline_guide(self):
        with app.test_client() as client:
            shell = client.get("/").get_data(as_text=True)
            self.assertEqual(shell.count('id="openManual"'), 1)
            self.assertIn(HELP + "manual.js", shell)
            self.assertIn(HELP + "manual.css", shell)
            guide = client.get(HELP + "guide.html")
            self.assertEqual(guide.status_code, 200)
            contents = Contents()
            contents.feed(guide.get_data(as_text=True))
            self.assertEqual(contents.links, ["#" + name for name in contents.topics])
            self.assertEqual(len(contents.topics), len(set(contents.topics)))
            self.assertEqual(len(contents.images), 1 + len(contents.topics))
            self.assertTrue(all(contents.images))
            self.assertEqual(len(contents.routes), len(set(contents.routes)))
            self.assertLessEqual(
                {"home", "video", "replay", "practice", "performance", "players",
                 "build-orders", "settings"}, set(contents.routes)
            )
            for path in contents.assets:
                with self.subTest(path=path):
                    self.assertTrue(path.startswith(HELP) and ".." not in path)
                    with client.get(path) as response:
                        self.assertEqual(response.status_code, 200)
                        if path.endswith(".jpg"):
                            self.assertEqual(response.mimetype, "image/jpeg")
                            self.assertTrue(response.data.startswith(b"\xff\xd8"))

    def test_pdf_is_a_local_file(self):
        filename = "SC2-Master-Coach-Guide.pdf"
        with app.test_client() as client:
            script = client.get(HELP + "manual.js").get_data(as_text=True)
            self.assertIn(HELP + filename, script)
            with client.get(HELP + filename) as pdf:
                self.assertEqual(pdf.status_code, 200)
                self.assertEqual(pdf.mimetype, "application/pdf")
                self.assertTrue(pdf.data.startswith(b"%PDF-"))
                self.assertTrue(pdf.data.rstrip().endswith(b"%%EOF"))
                self.assertEqual(pdf.data, (STATIC / HELP.strip("/") / filename).read_bytes())
