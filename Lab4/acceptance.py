"""Executable acceptance checks for Lab 4, variant 12."""
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Tuple


@dataclass
class Request:
    request_id: int
    submitted_at: str
    status: str = "WAITING"


class Waitlist:
    def __init__(self, capacity: int = 2):
        if not isinstance(capacity, int) or capacity < 0:
            raise ValueError("capacity must be a non-negative integer")
        self.capacity = capacity
        self.requests: Dict[int, Request] = {}

    @staticmethod
    def _validate(request_id: int, submitted_at: str) -> None:
        if not isinstance(request_id, int) or isinstance(request_id, bool) or request_id <= 0:
            raise ValueError("ID must be a positive integer")
        try:
            parsed = datetime.strptime(submitted_at, "%H:%M")
        except (TypeError, ValueError):
            raise ValueError("time must use HH:MM format")
        if parsed.strftime("%H:%M") != submitted_at:
            raise ValueError("time must use zero-padded HH:MM format")

    @staticmethod
    def _key(request: Request) -> Tuple[str, int]:
        return request.submitted_at, request.request_id

    def ordered(self) -> List[Request]:
        return sorted(
            (r for r in self.requests.values() if r.status != "CANCELLED"),
            key=self._key
        )

    def _assign_initial_offers(self) -> None:
        for index, request in enumerate(self.ordered()):
            request.status = "OFFERED" if index < self.capacity else "WAITING"

    def add_request(self, request_id: int, submitted_at: str) -> bool:
        self._validate(request_id, submitted_at)
        if request_id in self.requests:
            return False
        self.requests[request_id] = Request(request_id, submitted_at)
        self._assign_initial_offers()
        return True

    def cancel(self, request_id: int) -> bool:
        request = self.requests.get(request_id)
        if request is None or request.status == "CANCELLED":
            return False
        was_offered = request.status == "OFFERED"
        request.status = "CANCELLED"
        if was_offered:
            waiting = [r for r in self.ordered() if r.status == "WAITING"]
            if waiting:
                waiting[0].status = "OFFERED"
        return True

    def status_map(self) -> Dict[int, str]:
        return {r.request_id: r.status for r in self.requests.values()}

    def waiting_order(self) -> List[int]:
        return [r.request_id for r in self.ordered() if r.status == "WAITING"]

    def offered_ids(self) -> List[int]:
        return [r.request_id for r in self.ordered() if r.status == "OFFERED"]


def build_control_case() -> Waitlist:
    queue = Waitlist(capacity=2)
    # Два місця; часи 15:05, 15:04, 15:04.
    # Менший ID має перевагу за однакового часу.
    queue.add_request(301, "15:05")
    queue.add_request(204, "15:04")
    queue.add_request(105, "15:04")
    return queue


def run_acceptance_tests() -> Tuple[int, int, List[str]]:
    import unittest

    class AcceptanceTests(unittest.TestCase):
        def test_AC01_two_1504_requests_are_offered(self):
            q = build_control_case()
            self.assertEqual(set(q.offered_ids()), {105, 204})
            self.assertEqual(q.status_map()[301], "WAITING")

        def test_AC02_capacity_is_not_exceeded(self):
            q = build_control_case()
            self.assertLessEqual(len(q.offered_ids()), 2)
            self.assertEqual(len(q.offered_ids()), 2)

        def test_AC03_lower_id_wins_tie(self):
            q = Waitlist(2)
            q.add_request(110, "15:04")
            q.add_request(90, "15:04")
            self.assertEqual([r.request_id for r in q.ordered()], [90, 110])

        def test_AC04_cancelled_offer_promotes_next(self):
            q = build_control_case()
            self.assertTrue(q.cancel(105))
            self.assertEqual(q.status_map()[301], "OFFERED")
            self.assertEqual(q.status_map()[204], "OFFERED")

        def test_AC05_cancel_middle_waiting_preserves_other_order(self):
            q = Waitlist(1)
            q.add_request(401, "15:01")
            q.add_request(402, "15:02")
            q.add_request(403, "15:03")
            self.assertEqual(q.waiting_order(), [402, 403])
            self.assertTrue(q.cancel(402))
            self.assertEqual(q.waiting_order(), [403])

        def test_AC06_duplicate_id_rejected_without_change(self):
            q = build_control_case()
            before = q.status_map().copy()
            self.assertFalse(q.add_request(105, "15:00"))
            self.assertEqual(q.status_map(), before)

        def test_AC07_invalid_time_rejected_without_change(self):
            q = Waitlist(2)
            with self.assertRaises(ValueError):
                q.add_request(501, "25:70")
            self.assertEqual(q.status_map(), {})

        def test_AC08_zero_capacity_offers_none(self):
            q = Waitlist(0)
            q.add_request(601, "15:00")
            self.assertEqual(q.offered_ids(), [])
            self.assertEqual(q.waiting_order(), [601])

        def test_AC09_result_is_deterministic(self):
            a = build_control_case()
            b = build_control_case()
            self.assertEqual(a.status_map(), b.status_map())
            self.assertEqual(a.offered_ids(), b.offered_ids())

        def test_AC10_change_impact_capacity_one(self):
            q = Waitlist(1)
            q.add_request(301, "15:05")
            q.add_request(204, "15:04")
            q.add_request(105, "15:04")
            self.assertEqual(q.offered_ids(), [105])
            self.assertEqual(q.waiting_order(), [204, 301])
            q.cancel(105)
            self.assertEqual(q.offered_ids(), [204])

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(AcceptanceTests)
    result = unittest.TestResult()
    suite.run(result)
    details = [f"FAIL: {test}: {err.splitlines()[-1]}" for test, err in result.failures]
    details += [f"ERROR: {test}: {err.splitlines()[-1]}" for test, err in result.errors]
    return suite.countTestCases(), len(result.failures) + len(result.errors), details


if __name__ == "__main__":
    total, failed, details = run_acceptance_tests()
    print(f"Acceptance tests: {total - failed}/{total} passed; {failed} failed")
    for line in details:
        print(line)
    raise SystemExit(1 if failed else 0)
