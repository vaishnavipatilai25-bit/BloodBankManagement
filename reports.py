import os
import pandas as pd
from database import DatabaseManager
from config import REPORTS_DIR


class ReportExporter:
    def __init__(self):
        self.db = DatabaseManager()
        os.makedirs(REPORTS_DIR, exist_ok=True)

    def export_inventory_csv(self):
        rows = self.db.execute_query("SELECT * FROM blood_units", fetch=True, dictionary=True)
        path = os.path.join(REPORTS_DIR, "blood_inventory_report.csv")
        pd.DataFrame(rows).to_csv(path, index=False)
        return path

    def export_allocations_csv(self):
        query = """
            SELECT a.allocation_id, a.request_id, r.priority, r.blood_group AS requested_group,
                   a.unit_id, u.blood_group AS issued_group, a.allocated_at
            FROM allocations a
            JOIN blood_requests r ON a.request_id = r.request_id
            JOIN blood_units u ON a.unit_id = u.unit_id
        """
        rows = self.db.execute_query(query, fetch=True, dictionary=True)
        path = os.path.join(REPORTS_DIR, "allocations_report.csv")
        pd.DataFrame(rows).to_csv(path, index=False)
        return path