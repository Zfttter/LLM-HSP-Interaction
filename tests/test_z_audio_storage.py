"""Audio upload tests use synthetic bytes and mocked HTTP."""
import os
import unittest
from unittest.mock import patch
import tempfile

os.environ.setdefault("HSP_MODE", "preview")
with tempfile.TemporaryDirectory() as directory:
    os.environ.setdefault("HSP_PREVIEW_DIR", directory)
    from app import audio_storage


class AudioStorageTests(unittest.TestCase):
    def test_object_identity_and_upload(self):
        first = audio_storage.object_path("sid", "session", 1, "audio/webm", b"first")
        self.assertEqual(first, audio_storage.object_path("sid", "session", 1, "audio/webm", b"first"))
        self.assertNotEqual(first, audio_storage.object_path("sid", "session", 1, "audio/webm", b"second"))
        with patch.object(audio_storage.cfg, "SUPABASE_URL", "https://example.supabase.co"), \
             patch.object(audio_storage.cfg, "SUPABASE_STORAGE_KEY", "sb_secret_test"), \
             patch.object(audio_storage.httpx, "post") as post:
            audio_storage.upload(first, "audio/webm", b"first")
            self.assertEqual(post.call_args.args[0], "https://example.supabase.co/storage/v1/object/hsp-audio/" + first)
            self.assertEqual(post.call_args.kwargs["content"], b"first")
            post.return_value.raise_for_status.assert_called_once()
