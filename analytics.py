import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from database import DatabaseManager
from config import REPORTS_DIR


class BloodBankAnalytics:
    def __init__(self):
        self.db = DatabaseManager()
        os.makedirs(REPORTS_DIR, exist_ok=True)

    def get_summary_metrics(self):
        total_donors = self.db.execute_query("SELECT COUNT(*) AS cnt FROM donors", fetch_one=True, dictionary=True)["cnt"]
        avail_units = self.db.execute_query(
            "SELECT COUNT(*) AS cnt FROM blood_units WHERE status = 'Available' AND expiry_date >= CURDATE()",
            fetch_one=True, dictionary=True
        )["cnt"]
        expired_units = self.db.execute_query(
            "SELECT COUNT(*) AS cnt FROM blood_units WHERE status = 'Expired'",
            fetch_one=True, dictionary=True
        )["cnt"]
        emerg_processed = self.db.execute_query(
            "SELECT COUNT(*) AS cnt FROM blood_requests WHERE priority = 'Emergency' AND status != 'Pending'",
            fetch_one=True, dictionary=True
        )["cnt"]

        return {
            "total_donors": total_donors,
            "available_units": avail_units,
            "expired_units": expired_units,
            "emergency_processed": emerg_processed,
        }

    def generate_charts(self):
        rows = self.db.execute_query("SELECT blood_group, status FROM blood_units", fetch=True, dictionary=True)
        if not rows:
            print("No blood unit data available to plot.")
            return

        df = pd.DataFrame(rows)
        available_df = df[df["status"] == "Available"]
        group_counts = available_df["blood_group"].value_counts()

        # Bar Chart: Available Units by Blood Group
        plt.figure(figsize=(8, 5))
        group_counts.plot(kind="bar", color="#c0392b", edgecolor="black")
        plt.title("Available Blood Units by Blood Group")
        plt.xlabel("Blood Group")
        plt.ylabel("Units Available")
        plt.xticks(rotation=0)
        plt.tight_layout()
        bar_path = os.path.join(REPORTS_DIR, "availability_bar_chart.png")
        plt.savefig(bar_path)
        plt.close()

        # Pie Chart: Inventory Status Distribution
        status_counts = df["status"].value_counts()
        plt.figure(figsize=(6, 6))
        status_counts.plot(kind="pie", autopct="%1.1f%%", startangle=140)
        plt.title("Blood Unit Status Distribution")
        plt.ylabel("")
        plt.tight_layout()
        pie_path = os.path.join(REPORTS_DIR, "status_pie_chart.png")
        plt.savefig(pie_path)
        plt.close()

        counts_array = np.array(group_counts.values) if len(group_counts) > 0 else np.array([0])
        print(f"Charts saved to '{REPORTS_DIR}/'. Mean units per active group: {np.mean(counts_array):.2f}")