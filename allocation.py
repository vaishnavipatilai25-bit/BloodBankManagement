from database import DatabaseManager
from compatibility import CompatibilityChecker
from inventory import InventoryManager


class AllocationEngine:
    def __init__(self):
        self.db = DatabaseManager()
        self.inventory = InventoryManager()

    def allocate_request(self, request_id):
        # Ensure expired units are swept before allocation
        self.inventory.mark_expired_units()

        conn = self.db.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            conn.start_transaction()

            cursor.execute("SELECT * FROM blood_requests WHERE request_id = %s FOR UPDATE", (request_id,))
            req = cursor.fetchone()
            if not req:
                raise ValueError(f"Request {request_id} not found.")
            if req["status"] != "Pending":
                raise ValueError(f"Request {request_id} is already {req['status']}.")

            compatible_groups = CompatibilityChecker.get_compatible_groups(req["blood_group"])
            placeholders = ", ".join(["%s"] * len(compatible_groups))

            # FEFO query: compatible, available, non-expired, earliest expiry first
            query = f"""
                SELECT unit_id, blood_group, expiry_date
                FROM blood_units
                WHERE status = 'Available'
                  AND expiry_date >= CURDATE()
                  AND blood_group IN ({placeholders})
                ORDER BY expiry_date ASC
                LIMIT %s
                FOR UPDATE
            """
            params = tuple(compatible_groups) + (req["units_requested"],)
            cursor.execute(query, params)
            matched_units = cursor.fetchall()

            if not matched_units:
                conn.rollback()
                return [], "No compatible available units found."

            allocated_ids = []
            for unit in matched_units:
                cursor.execute(
                    "UPDATE blood_units SET status = 'Issued' WHERE unit_id = %s",
                    (unit["unit_id"],)
                )
                cursor.execute(
                    "INSERT INTO allocations (request_id, unit_id) VALUES (%s, %s)",
                    (request_id, unit["unit_id"])
                )
                allocated_ids.append(unit["unit_id"])

            new_status = "Fulfilled" if len(allocated_ids) == req["units_requested"] else "Partially Fulfilled"
            cursor.execute(
                "UPDATE blood_requests SET status = %s WHERE request_id = %s",
                (new_status, request_id)
            )

            self.db.log_action(
                "FEFO_ALLOCATION",
                f"Request {request_id} ({new_status}): allocated {allocated_ids}",
                conn
            )
            conn.commit()
            return allocated_ids, f"Request {new_status}. Allocated units: {', '.join(allocated_ids)}"
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Allocation transaction failed: {e}")
        finally:
            cursor.close()
            conn.close()