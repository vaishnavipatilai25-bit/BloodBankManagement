from donor import DonorManager
from inventory import InventoryManager
from compatibility import CompatibilityChecker
from request import RequestManager
from allocation import AllocationEngine
from analytics import BloodBankAnalytics
from reports import ReportExporter


def main_menu():
    donors = DonorManager()
    inventory = InventoryManager()
    requests = RequestManager()
    allocator = AllocationEngine()
    analytics = BloodBankAnalytics()
    exporter = ReportExporter()

    while True:
        print("\n===================================================")
        print("  BLOOD BANK & EMERGENCY ALLOCATION SYSTEM")
        print("===================================================")
        print("1. Register New Donor")
        print("2. Update Donor Screening Status")
        print("3. View Donors / Donor History")
        print("4. Add Collected Blood Unit")
        print("5. View Inventory & Expiry/Low-Stock Alerts")
        print("6. Check ABO/Rh Compatibility")
        print("7. Create Hospital Blood Request")
        print("8. View Priority Request Queue")
        print("9. Allocate Next Request (FEFO Engine)")
        print("10. Analytics Summary & Generate Charts")
        print("11. Export CSV Reports")
        print("0. Exit")
        print("---------------------------------------------------")

        choice = input("Select an option: ").strip()

        try:
            if choice == "1":
                name = input("Full Name: ").strip()
                age = int(input("Age (18-65): ").strip())
                bg = input("Blood Group (O-, O+, A-, A+, B-, B+, AB-, AB+): ").strip()
                contact = input("Contact Number: ").strip()
                did = donors.register_donor(name, age, bg, contact)
                print(f"[SUCCESS] Donor registered with ID: {did}")

            elif choice == "2":
                did = input("Donor ID: ").strip()
                status = input("Status (Approved / Deferred / Pending): ").strip()
                staff = input("Authorized Staff Name: ").strip()
                donors.update_screening_status(did, status, staff)
                print("[SUCCESS] Screening status updated.")

            elif choice == "3":
                sub = input("Enter Donor ID for history (or press Enter to list all): ").strip()
                if sub:
                    for row in donors.get_donor_history(sub):
                        print(row)
                else:
                    for d in donors.list_donors():
                        print(f"{d['donor_id']} | {d['full_name']} | {d['blood_group']} | {d['screening_status']}")

            elif choice == "4":
                did = input("Approved Donor ID: ").strip()
                bg = input("Blood Group: ").strip()
                staff = input("Collecting Staff Name: ").strip()
                uid = inventory.add_blood_unit(did, bg, staff_name=staff)
                print(f"[SUCCESS] Blood unit added with ID: {uid}")

            elif choice == "5":
                print("\n--- Current Blood Units ---")
                for u in inventory.get_inventory():
                    print(f"{u['unit_id']} | {u['blood_group']} | Exp: {u['expiry_date']} | {u['status']}")
                exp_soon, low = inventory.get_alerts()
                print("\n--- Alerts ---")
                print(f"Expiring Soon: {len(exp_soon)} unit(s)")
                for item in exp_soon:
                    print(f"  - {item['unit_id']} ({item['blood_group']}) exp {item['expiry_date']}")
                print(f"Low Stock Groups: {low}")

            elif choice == "6":
                rec = input("Recipient Blood Group: ").strip()
                comp = CompatibilityChecker.get_compatible_groups(rec)
                print(f"Compatible donor groups for {rec.upper()}: {', '.join(comp)}")
                print(CompatibilityChecker.MANDATORY_WARNING)

            elif choice == "7":
                hid = input("Hospital ID (e.g., H001): ").strip()
                bg = input("Requested Blood Group: ").strip()
                qty = int(input("Units Requested: ").strip())
                prio = input("Priority (Emergency / Normal): ").strip().capitalize()
                rid = requests.create_request(hid, bg, qty, prio)
                print(f"[SUCCESS] Request created with ID: {rid}")

            elif choice == "8":
                queue = requests.get_priority_queue()
                if not queue:
                    print("No pending requests.")
                for r in queue:
                    print(f"[{r['priority']}] {r['request_id']} | {r['blood_group']} x{r['units_requested']} | Hospital: {r['hospital_id']}")

            elif choice == "9":
                queue = requests.get_priority_queue()
                if not queue:
                    print("No pending requests to allocate.")
                    continue
                target = queue[0]
                print(f"Allocating highest-priority request: {target['request_id']} ({target['priority']} - {target['blood_group']} x{target['units_requested']})")
                print(CompatibilityChecker.MANDATORY_WARNING)
                _, msg = allocator.allocate_request(target["request_id"])
                print(f"[RESULT] {msg}")

            elif choice == "10":
                metrics = analytics.get_summary_metrics()
                print("\n--- Key Metrics ---")
                for k, v in metrics.items():
                    print(f"{k.replace('_', ' ').title()}: {v}")
                analytics.generate_charts()

            elif choice == "11":
                p1 = exporter.export_inventory_csv()
                p2 = exporter.export_allocations_csv()
                print(f"[SUCCESS] Reports exported:\n  - {p1}\n  - {p2}")

            elif choice == "0":
                print("Exiting Blood Bank Management System. Goodbye!")
                break
            else:
                print("[ERROR] Invalid menu choice.")

        except Exception as e:
            print(f"[ERROR] {e}")


if __name__ == "__main__":
    main_menu()