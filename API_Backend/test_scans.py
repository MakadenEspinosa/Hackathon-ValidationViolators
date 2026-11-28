import io
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from bson import ObjectId
from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from requests.exceptions import HTTPError

import api
import arduino_listener


class AttendanceTests(unittest.IsolatedAsyncioTestCase):
    async def test_scan_returns_serializable_persisted_entry(self):
        users = AsyncMock()
        users.find_one.return_value = {"_id": "2AE5914F"}
        entries = AsyncMock()
        inserted_id = ObjectId()

        async def insert(document):
            document["_id"] = inserted_id

        entries.insert_one.side_effect = insert
        with patch.object(api, "users_collection", users), patch.object(
            api, "entries_collection", entries
        ):
            result = await api.record_attendance(api.CardScan(uid="2a e5 91 4f"))

        users.find_one.assert_awaited_once_with({"_id": "2AE5914F"}, {"_id": 1})
        entries.insert_one.assert_awaited_once()
        response = jsonable_encoder(result)
        saved = entries.insert_one.call_args.args[0]
        self.assertEqual(response["entry"]["_id"], str(inserted_id))
        self.assertEqual(response["entry"]["id"], saved["id"])
        self.assertEqual(response["entry"]["userId"], "2AE5914F")
        self.assertEqual(response["entry"]["scanTime"], saved["scanTime"].isoformat())

    async def test_unknown_card_does_not_write(self):
        users = AsyncMock()
        users.find_one.return_value = None
        entries = AsyncMock()
        with patch.object(api, "users_collection", users), patch.object(
            api, "entries_collection", entries
        ):
            with self.assertRaises(HTTPException) as error:
                await api.record_attendance(api.CardScan(uid="2AE5914F"))
        self.assertEqual(error.exception.status_code, 404)
        entries.insert_one.assert_not_awaited()

    async def test_invalid_uid_does_not_access_database(self):
        users = AsyncMock()
        entries = AsyncMock()
        with patch.object(api, "users_collection", users), patch.object(
            api, "entries_collection", entries
        ):
            with self.assertRaises(HTTPException) as error:
                await api.record_attendance(api.CardScan(uid="Place your card near the reader..."))
        self.assertEqual(error.exception.status_code, 400)
        users.find_one.assert_not_awaited()
        entries.insert_one.assert_not_awaited()


class ListenerTests(unittest.TestCase):
    def run_listener(self, lines, response):
        device = MagicMock()
        device.__enter__.return_value.readline.side_effect = [*lines, KeyboardInterrupt()]
        output = io.StringIO()
        errors = io.StringIO()
        with patch.dict(
            arduino_listener.os.environ,
            {"ARDUINO_PORT": "COM8", "API_URL": "http://127.0.0.1:8000/attendance/scan"},
        ), patch.object(arduino_listener.serial, "Serial", return_value=device), patch.object(
            arduino_listener.requests, "post", return_value=response
        ) as post, patch("sys.stdout", output), patch("sys.stderr", errors):
            self.assertEqual(arduino_listener.main(), 0)
        return post, output.getvalue(), errors.getvalue()

    def test_startup_ignored_and_card_sent_to_scan_endpoint(self):
        response = MagicMock()
        response.text = '{"message":"Attendance recorded"}'
        post, output, errors = self.run_listener(
            [b"Place your card near the reader...\r\n", b"Card UID: 2a e5 91 4f\r\n"],
            response,
        )
        post.assert_called_once_with(
            "http://127.0.0.1:8000/attendance/scan",
            json={"uid": "2AE5914F"},
            timeout=5,
        )
        self.assertIn("Recorded UID: 2AE5914F", output)
        self.assertEqual(errors, "")

    def test_failed_request_reports_api_detail_not_success(self):
        response = MagicMock()
        response.text = '{"detail":"No user is registered for this card"}'
        response.raise_for_status.side_effect = HTTPError("404", response=response)
        post, output, errors = self.run_listener([b"Card UID: 2A E5 91 4F\n"], response)
        post.assert_called_once()
        self.assertNotIn("Recorded UID:", output)
        self.assertIn("No user is registered for this card", errors)


if __name__ == "__main__":
    unittest.main()
