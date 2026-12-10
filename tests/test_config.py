"""Configuration validation tests."""

import unittest
from unittest.mock import patch

import config


class ConfigTests(unittest.TestCase):
    def test_rejects_missing_mongodb_uri(self):
        with patch.object(config, "MONGODB_URI", ""):
            with self.assertRaisesRegex(ValueError, "MONGODB_URI is missing"):
                config.validate_config()

    def test_accepts_mongodb_srv_uri(self):
        with patch.object(config, "MONGODB_URI", "mongodb+srv://user:pass@example.mongodb.net/db"):
            config.validate_config()

    def test_rejects_non_768_embedding_dimension(self):
        with patch.object(config, "EMBEDDING_DIMENSIONS", 384):
            with self.assertRaisesRegex(ValueError, "768-dimensional"):
                config.validate_config()


if __name__ == "__main__":
    unittest.main()
