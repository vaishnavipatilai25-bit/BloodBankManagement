import uuid
from database import DatabaseManager
from model import Donor


class DonorManager:
    def __init__(self):
        self.db = DatabaseManager()

    def register_donor(self, full_name, age, blood_group, contact):
        donor_id = f"D{str(uuid.uuid4().int)[:5]}"
        donor = Donor(donor_id, full_name, age, blood_group.upper(), contact)

        query = """
            INSERT INTO donors (donor_id, full_name, age, blood_group, contact, screening_status)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        self.db.execute_query(query, (
            donor.donor_id, donor.name, donor.age,
            donor.blood_group, donor.contact, donor.screening_status
        ))
        self.db.log_action("DONOR_REGISTER", f"Registered donor {donor.donor_id} ({donor.blood_group})")
        return donor.donor_id

    def update_screening_status(self, donor_id, status, staff_name):
        if status not in ("Pending", "Approved", "Deferred"):
            raise ValueError("Invalid screening status.")
        query = "UPDATE donors SET screening_status = %s WHERE donor_id = %s"
        rows = self.db.execute_query(query, (status, donor_id))
        if rows == 0:
            raise ValueError(f"Donor ID {donor_id} not found.")
        self.db.log_action("SCREENING_UPDATE", f"Donor {donor_id} set to {status} by {staff_name}")

    def list_donors(self):
        return self.db.execute_query(
            "SELECT * FROM donors ORDER BY created_at DESC", fetch=True, dictionary=True
        )

    def get_donor_history(self, donor_id):
        query = """
            SELECT d.donor_id, d.full_name, d.blood_group, d.screening_status,
                   dn.donation_date, dn.volume_ml, dn.staff_name
            FROM donors d
            LEFT JOIN donations dn ON d.donor_id = dn.donor_id
            WHERE d.donor_id = %s
            ORDER BY dn.donation_date DESC
        """
        return self.db.execute_query(query, (donor_id,), fetch=True, dictionary=True)