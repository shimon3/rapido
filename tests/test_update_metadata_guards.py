"""Defense-in-depth checks for the read-only release notification flow."""
import io
import json
import unittest
from unittest.mock import patch

import app

BASE_URL = "https://github.com/shimon3/rapido/releases"
TAG = "v1.3.0"
NAME = "Rapido-Setup-1.3.0.exe"
INSTALLER = f"{BASE_URL}/download/{TAG}/{NAME}"
RELEASE = f"{BASE_URL}/tag/{TAG}"


def payload():
    return {
        "tag_name": TAG, "draft": False, "prerelease": False,
        "assets": [{"name": NAME, "state": "uploaded", "size": 100, "browser_download_url": INSTALLER}],
    }


class Response(io.BytesIO):
    def __init__(self, data, url=app._UPDATE_API_URL):
        super().__init__(json.dumps(data).encode("utf-8"))
        self.url = url

    def geturl(self):
        return self.url


class UpdateMetadataGuards(unittest.TestCase):
    def fetch(self, data, url=app._UPDATE_API_URL):
        with patch.object(app.urllib.request, "urlopen", return_value=Response(data, url)):
            return app._latest_rapido_release()

    def test_valid_stable_offers_exact_installer(self):
        self.assertEqual(self.fetch(payload()), ("1.3.0", INSTALLER))

    def test_contradictory_or_missing_release_flags_fail_closed(self):
        for flag in ("draft", "prerelease"):
            for value in (True, None, 0, "false"):
                with self.subTest(flag=flag, value=value):
                    item = payload()
                    item[flag] = value
                    with self.assertRaises(ValueError):
                        self.fetch(item)
            item = payload()
            del item[flag]
            with self.subTest(missing=flag), self.assertRaises(ValueError):
                self.fetch(item)

    def test_noncanonical_or_nonfinal_tag_rejected(self):
        for tag in ("v1.3.0-beta.2", "v01.3.0", "v1.3.000", "v١.٣.٠", "v100000.3.0",
                    "v1.3.0\n", ["v1.3.0"], 130, None):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                self.fetch({**payload(), "tag_name": tag})

    def test_invalid_or_unfinished_installer_falls_back_to_release_page(self):
        for fields in ({"state": "new"}, {"state": None}, {"size": 0}, {"size": -1},
                       {"size": True}, {"size": "100"}, {"size": None},
                       {"browser_download_url": " " + INSTALLER},
                       {"browser_download_url": INSTALLER + "\n"},
                       {"browser_download_url": INSTALLER + "?query=1"},
                       {"browser_download_url": "https://example.invalid/installer.exe"}):
            with self.subTest(fields=fields):
                item = payload()
                item["assets"][0].update(fields)
                self.assertEqual(self.fetch(item), ("1.3.0", RELEASE))
        for key in ("size", "state"):
            item = payload()
            del item["assets"][0][key]
            with self.subTest(missing=key):
                self.assertEqual(self.fetch(item), ("1.3.0", RELEASE))

    def test_response_origin_must_be_literal_expected_url(self):
        for url in (" " + app._UPDATE_API_URL, app._UPDATE_API_URL + "\n",
                    app._UPDATE_API_URL + "?redirect=1",
                    app._UPDATE_API_URL.replace("api.github.com", "API.GITHUB.COM")):
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.fetch(payload(), url)


if __name__ == "__main__":
    unittest.main()
