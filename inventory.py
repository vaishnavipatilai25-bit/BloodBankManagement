import uuid
from datetime import date, timedelta
from database import DatabaseManager
from model import BloodUnit
from config import LOW_STOCK_THRESHOLD, EXPIRY_WARNING_DAYS


class InventoryManager:
    def __init__(self):
        self.db = DatabaseManager()

    def add_blood_unit(self, donor_id, blood_group, collection_date=None, shelf_life_days=42, staff_name="System"):
        donor = self.db.execute_query(
            "SELECT screening_status FROM donors WHERE donor_id = %s",
            (donor_id,), fetch_one=True, dictionary=True
        )
        if not donor:
            raise ValueError(f"Donor {donor_id} does not exist.")
        if donor["screening_status"] != "Approved":
            raise ValueError(f"Donor {donor_id} is not approved for donation (Status: {donor['screening_status']}).")

        coll_date = collection_date or date.today()
        exp_date = coll_date + timedelta(days=shelf_life_days)
        unit_id = f"U{str(uuid.uuid4().int)[:5]}"

        unit = BloodUnit(unit_id, donor_id, blood_group.upper(), coll_date, exp_date)

        conn = self.db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO blood_units (unit_id, donor_id, blood_group, collection_date, expiry_date, status)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (unit.unit_id, unit.donor_id, unit.blood_group, unit.collection_date, unit.expiry_date, unit.status))

            cursor.execute("""
                INSERT INTO donations (donor_id, donation_date, volume_ml, staff_name)
                VALUES (%s, %s, %s, %s)
            """, (donor_id, coll_date, 450, staff_name))

            self.db.log_action("UNIT_ADDED", f"Added unit {unit.unit_id} ({unit.blood_group}) exp {unit.expiry_date}", conn)
            conn.commit()
            return unit.unit_id
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to add blood unit: {e}")
        finally:
            cursor.close()
            conn.close()

    def mark_expired_units(self):
        query = """
            UPDATE blood_units
            SET status = 'Expired'
            WHERE status = 'Available' AND expiry_date < CURDATE()
        """
        updated = self.db.execute_query(query)
        if updated > 0:
            self.db.log_action("EXPIRY_SWEEP", f"Marked {updated} overdue units as Expired")
        return updated

    def get_inventory(self):
        self.mark_expired_units()
        return self.db.execute_query(
            "SELECT * FROM blood_units ORDER BY expiry_date ASC", fetch=True, dictionary=True
        )

    def get_alerts(self):
        self.mark_expired_units()
        expiring_soon = self.db.execute_query("""
            SELECT unit_id, blood_group, expiry_date
            FROM blood_units
            WHERE status = 'Available' AND expiry_date <= CURDATE() + INTERVAL %s DAY
            ORDER BY expiry_date ASC
        """, (EXPIRY_WARNING_DAYS,), fetch=True, dictionary=True)

        low_stock = self.db.execute_query("""
            SELECT blood_group, COUNT(*) AS available_count
            FROM blood_units
            WHERE status = 'Available'
            GROUP BY blood_group
            HAVING available_count < %s
        """, (LOW_STOCK_THRESHOLD,), fetch=True, dictionary=True)

        return expiring_soon, low_stock