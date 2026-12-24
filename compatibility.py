class CompatibilityChecker:
    """Preliminary red blood cell ABO/Rh compatibility filter."""

    COMPATIBILITY_MAP = {
        "O-": ["O-"],
        "O+": ["O-", "O+"],
        "A-": ["O-", "A-"],
        "A+": ["O-", "O+", "A-", "A+"],
        "B-": ["O-", "B-"],
        "B+": ["O-", "O+", "B-", "B+"],
        "AB-": ["O-", "A-", "B-", "AB-"],
        "AB+": ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"],
    }

    MANDATORY_WARNING = (
        "[SAFETY NOTICE] Preliminary ABO/Rh compatibility check only. "
        "Laboratory crossmatching and authorization by qualified medical "
        "professionals are mandatory prior to transfusion."
    )

    @classmethod
    def get_compatible_groups(cls, recipient_group):
        group = recipient_group.upper().strip()
        if group not in cls.COMPATIBILITY_MAP:
            raise ValueError(f"Invalid recipient blood group: {recipient_group}")
        return cls.COMPATIBILITY_MAP[group]

    @classmethod
    def is_compatible(cls, donor_group, recipient_group):
        compatible = cls.get_compatible_groups(recipient_group)
        return donor_group.upper().strip() in compatible