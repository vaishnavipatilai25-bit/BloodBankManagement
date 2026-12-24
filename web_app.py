import os
from datetime import date, datetime
from flask import Flask, jsonify, render_template, request, send_file

from allocation import AllocationEngine
from analytics import BloodBankAnalytics
from compatibility import CompatibilityChecker
from config import REPORTS_DIR
from database import DatabaseManager
from donor import DonorManager
from inventory import InventoryManager
from reports import ReportExporter
from request import RequestManager

app = Flask(__name__)

db = DatabaseManager()
donors_mgr = DonorManager()
inventory_mgr = InventoryManager()
requests_mgr = RequestManager()
allocator = AllocationEngine()
analytics_mgr = BloodBankAnalytics()
reports_mgr = ReportExporter()


def _serialize_row(row):
    out = {}
    for k, v in row.items():
        if isinstance(v, (date, datetime)):
            out[k] = v.isoformat()
        else:
            out[k] = v
    return out


@app.errorhandler(ValueError)
def handle_value_error(err):
    return jsonify({"error": str(err)}), 400


@app.errorhandler(Exception)
def handle_general_error(err):
    return jsonify({"error": str(err)}), 500


@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/api/summary")
def api_summary():
    summary = analytics_mgr.get_summary_metrics()
    units = inventory_mgr.get_inventory()
    group_counts = {}
    for u in units:
        if u["status"] == "Available":
            bg = u["blood_group"]
            group_counts[bg] = group_counts.get(bg, 0) + 1
    summary["available_by_group"] = group_counts
    return jsonify(summary)


@app.route("/api/donors", methods=["GET", "POST"])
def api_donors():
    if request.method == "GET":
        rows = [_serialize_row(r) for r in donors_mgr.list_donors()]
        return jsonify(rows)

    data = request.get_json(force=True) or {}
    donor_id = donors_mgr.register_donor(
        full_name=str(data.get("full_name", "")).strip(),
        age=int(data.get("age", 0)),
        blood_group=str(data.get("blood_group", "")).strip(),
        contact=str(data.get("contact", "")).strip(),
    )
    return jsonify({"donor_id": donor_id, "message": "Donor registered."}), 201


@app.route("/api/donors/<donor_id>/screening", methods=["PATCH", "POST"])
def api_donor_screening(donor_id):
    data = request.get_json(force=True) or {}
    status = str(data.get("status", "")).strip()
    staff_name = str(data.get("staff_name", "Web Staff")).strip()
    donors_mgr.update_screening_status(donor_id, status, staff_name)
    return jsonify({"donor_id": donor_id, "status": status})


@app.route("/api/donors/<donor_id>/history")
def api_donor_history(donor_id):
    rows = [_serialize_row(r) for r in donors_mgr.get_donor_history(donor_id)]
    return jsonify(rows)


@app.route("/api/inventory", methods=["GET", "POST"])
def api_inventory():
    if request.method == "GET":
        units = [_serialize_row(u) for u in inventory_mgr.get_inventory()]
        expiring_soon, low_stock = inventory_mgr.get_alerts()
        return jsonify({
            "units": units,
            "expiring_soon": [_serialize_row(x) for x in expiring_soon],
            "low_stock": low_stock,
        })

    data = request.get_json(force=True) or {}
    shelf_life = int(data.get("shelf_life_days", 42))
    staff_name = str(data.get("staff_name", "Web Staff")).strip()
    unit_id = inventory_mgr.add_blood_unit(
        donor_id=str(data.get("donor_id", "")).strip(),
        blood_group=str(data.get("blood_group", "")).strip(),
        shelf_life_days=shelf_life,
        staff_name=staff_name,
    )
    return jsonify({"unit_id": unit_id, "message": "Blood unit added."}), 201


@app.route("/api/inventory/sweep", methods=["POST"])
def api_inventory_sweep():
    updated = inventory_mgr.mark_expired_units()
    return jsonify({"expired_marked": updated})


@app.route("/api/compatibility/<group>")
def api_compatibility(group):
    compatible = CompatibilityChecker.get_compatible_groups(group)
    return jsonify({
        "recipient": group.upper(),
        "compatible": compatible,
        "warning": CompatibilityChecker.MANDATORY_WARNING,
    })


@app.route("/api/hospitals", methods=["GET", "POST"])
def api_hospitals():
    if request.method == "GET":
        rows = db.execute_query("SELECT * FROM hospitals ORDER BY name", fetch=True, dictionary=True)
        return jsonify(rows)

    data = request.get_json(force=True) or {}
    hid = requests_mgr.register_hospital(
        name=str(data.get("name", "")).strip(),
        contact=str(data.get("contact", "")).strip(),
        address=str(data.get("address", "")).strip(),
    )
    return jsonify({"hospital_id": hid}), 201


@app.route("/api/requests", methods=["GET", "POST"])
def api_requests():
    if request.method == "GET":
        rows = db.execute_query(
            """
            SELECT r.*, h.name AS hospital_name
            FROM blood_requests r
            LEFT JOIN hospitals h ON r.hospital_id = h.hospital_id
            ORDER BY FIELD(r.priority, 'Emergency', 'Normal'), r.requested_at ASC
            """,
            fetch=True,
            dictionary=True,
        )
        return jsonify([_serialize_row(r) for r in rows])

    data = request.get_json(force=True) or {}
    req_id = requests_mgr.create_request(
        hospital_id=str(data.get("hospital_id", "")).strip(),
        blood_group=str(data.get("blood_group", "")).strip(),
        units_requested=int(data.get("units_requested", 0)),
        priority=str(data.get("priority", "Normal")).strip().capitalize(),
    )
    return jsonify({"request_id": req_id}), 201


@app.route("/api/queue")
def api_queue():
    queue = [_serialize_row(r) for r in requests_mgr.get_priority_queue()]
    return jsonify(queue)


@app.route("/api/allocate/next", methods=["POST"])
def api_allocate_next():
    queue = requests_mgr.get_priority_queue()
    if not queue:
        return jsonify({"allocated_ids": [], "message": "No pending requests to allocate."})
    target_id = queue[0]["request_id"]
    allocated_ids, message = allocator.allocate_request(target_id)
    return jsonify({
        "request_id": target_id,
        "allocated_ids": allocated_ids,
        "message": message,
    })


@app.route("/api/allocate/<request_id>", methods=["POST"])
def api_allocate_specific(request_id):
    allocated_ids, message = allocator.allocate_request(request_id)
    return jsonify({
        "request_id": request_id,
        "allocated_ids": allocated_ids,
        "message": message,
    })


@app.route("/api/allocations")
def api_allocations():
    rows = db.execute_query(
        """
        SELECT a.allocation_id, a.request_id, r.priority, r.blood_group AS requested_group,
               a.unit_id, u.blood_group AS issued_group, a.allocated_at
        FROM allocations a
        JOIN blood_requests r ON a.request_id = r.request_id
        JOIN blood_units u ON a.unit_id = u.unit_id
        ORDER BY a.allocated_at DESC
        """,
        fetch=True,
        dictionary=True,
    )
    return jsonify([_serialize_row(r) for r in rows])


@app.route("/api/audit-logs")
def api_audit_logs():
    rows = db.execute_query(
        "SELECT * FROM audit_logs ORDER BY logged_at DESC LIMIT 100",
        fetch=True,
        dictionary=True,
    )
    return jsonify([_serialize_row(r) for r in rows])


@app.route("/api/reports/export/<report_type>")
def api_export_report(report_type):
    if report_type == "inventory":
        path = reports_mgr.export_inventory_csv()
    elif report_type == "allocations":
        path = reports_mgr.export_allocations_csv()
    else:
        return jsonify({"error": "Unknown report type"}), 400

    abs_path = os.path.abspath(path)
    return send_file(abs_path, as_attachment=True) 

ALLOWED_REQUEST_STATUSES = {"Pending", "Fulfilled", "Partially Fulfilled", "Cancelled"}


@app.route("/api/requests/<request_id>/status", methods=["POST", "PATCH"])
def api_request_status(request_id):
    data = request.get_json(force=True) or {}
    new_status = str(data.get("status", "")).strip()
    if new_status not in ALLOWED_REQUEST_STATUSES:
        raise ValueError(f"Invalid request status: {new_status}")

    conn = db.get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()

        cursor.execute(
            "SELECT request_id, status FROM blood_requests WHERE request_id = %s FOR UPDATE",
            (request_id,),
        )
        req = cursor.fetchone()
        if not req:
            raise ValueError(f"Request {request_id} not found.")

        old_status = req["status"]
        released_units = []

        # If reopening a previously allocated request back to Pending, release its issued units
        if old_status in ("Fulfilled", "Partially Fulfilled") and new_status == "Pending":
            cursor.execute(
                "SELECT unit_id FROM allocations WHERE request_id = %s",
                (request_id,),
            )
            allocated_rows = cursor.fetchall()
            released_units = [row["unit_id"] for row in allocated_rows]

            if released_units:
                placeholders = ", ".join(["%s"] * len(released_units))
                cursor.execute(
                    f"""
                    UPDATE blood_units
                    SET status = CASE WHEN expiry_date < CURDATE() THEN 'Expired' ELSE 'Available' END
                    WHERE unit_id IN ({placeholders})
                    """,
                    tuple(released_units),
                )
                cursor.execute(
                    "DELETE FROM allocations WHERE request_id = %s",
                    (request_id,),
                )

        cursor.execute(
            "UPDATE blood_requests SET status = %s WHERE request_id = %s",
            (new_status, request_id),
        )

        desc = f"Request {request_id} status changed: {old_status} -> {new_status}"
        if released_units:
            desc += f" (released units: {', '.join(released_units)})"
        db.log_action("REQUEST_STATUS_UPDATE", desc, conn)

        conn.commit()
        return jsonify({
            "request_id": request_id,
            "old_status": old_status,
            "status": new_status,
            "released_units": released_units,
        })
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)