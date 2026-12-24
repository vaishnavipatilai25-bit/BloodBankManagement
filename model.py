from datetime import date

VALID_BLOOD_GROUPS = ("O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+")


class Person:
    """Base class demonstrating inheritance and encapsulation."""

    def __init__(self, name, contact):
        self._name = name
        self._contact = contact

    @property
    def name(self):
        return self._name

    @property
    def contact(self):
        return self._contact


class Donor(Person):
    def __init__(self, donor_id, full_name, age, blood_group, contact, screening_status="Pending"):
        super().__init__(full_name, contact)
        if not (18 <= age <= 65):
            raise ValueError("Donor age must be between 18 and 65.")
        if blood_group not in VALID_BLOOD_GROUPS:
            raise ValueError(f"Invalid blood group: {blood_group}")

        self.donor_id = donor_id
        self.age = age
        self.blood_group = blood_group
        self.screening_status = screening_status


class BloodUnit:
    def __init__(self, unit_id, donor_id, blood_group, collection_date, expiry_date, status="Available"):
        if blood_group not in VALID_BLOOD_GROUPS:
            raise ValueError(f"Invalid blood group: {blood_group}")
        if expiry_date < collection_date:
            raise ValueError("Expiry date cannot be earlier than collection date.")

        self.unit_id = unit_id
        self.donor_id = donor_id
        self.blood_group = blood_group
        self.collection_date = collection_date
        self.expiry_date = expiry_date
        self.status = status

    def is_expired(self):
        return self.expiry_date < date.today()


class Hospital(Person):
    def __init__(self, hospital_id, name, contact, address):
        super().__init__(name, contact)
        self.hospital_id = hospital_id
        self.address = address


class BloodRequest:
    def __init__(self, request_id, hospital_id, blood_group, units_requested, priority="Normal", status="Pending"):
        if blood_group not in VALID_BLOOD_GROUPS:
            raise ValueError(f"Invalid blood group: {blood_group}")
        if units_requested <= 0:
            raise ValueError("Units requested must be greater than zero.")
        if priority not in ("Emergency", "Normal"):
            raise ValueError("Priority must be 'Emergency' or 'Normal'.")

        self.request_id = request_id
        self.hospital_id = hospital_id
        self.blood_group = blood_group
        self.units_requested = units_requested
        self.priority = priority
        self.status = status