import uuid
import heapq
from database import DatabaseManager
from model import BloodRequest


class RequestManager:
    def __init__(self):
        self.db = DatabaseManager()

    def register_hospital(self, name, contact, address):
        hospital_id = f"H{str(uuid.uuid4().int)[:4]}"
        self.db.execute_query(
            "INSERT INTO hospitals (hospital_id, name, contact, address) VALUES (%s, %s, %s, %s)",
            (hospital_id, name, contact, address)
        )
        return hospital_id

    def create_request(self, hospital_id, blood_group, units_requested, priority="Normal"):
        request_id = f"REQ{str(uuid.uuid4().int)[:4]}"
        req = BloodRequest(request_id, hospital_id, blood_group.upper(), units_requested, priority)

        self.db.execute_query("""
            INSERT INTO blood_requests (request_id, hospital_id, blood_group, units_requested, priority, status)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (req.request_id, req.hospital_id, req.blood_group, req.units_requested, req.priority, req.status))

        self.db.log_action("REQUEST_CREATED", f"{req.priority} request {req.request_id} for {units_requested}x {req.blood_group}")
        return req.request_id

    def get_priority_queue(self):
        """Returns pending requests ordered by priority (Emergency first), then arrival time."""
        rows = self.db.execute_query(
            "SELECT * FROM blood_requests WHERE status = 'Pending' ORDER BY requested_at ASC",
            fetch=True, dictionary=True
        )
        pq = []
        for idx, row in enumerate(rows):
            rank = 0 if row["priority"] == "Emergency" else 1
            heapq.heappush(pq, (rank, idx, row))

        ordered = []
        while pq:
            ordered.append(heapq.heappop(pq)[2])
        return ordered