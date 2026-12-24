import mysql.connector
from mysql.connector import Error
from config import DB_CONFIG


class DatabaseManager:
    """Manages MySQL connections, queries, and audit logging."""

    def get_connection(self):
        try:
            return mysql.connector.connect(**DB_CONFIG)
        except Error as e:
            raise ConnectionError(f"Database connection failed: {e}")

    def execute_query(self, query, params=None, fetch=False, fetch_one=False, dictionary=False):
        conn = None
        cursor = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor(dictionary=dictionary)
            cursor.execute(query, params or ())

            if fetch_one:
                return cursor.fetchone()
            if fetch:
                return cursor.fetchall()

            conn.commit()
            return cursor.rowcount
        except Error as e:
            if conn:
                conn.rollback()
            raise RuntimeError(f"Database operation error: {e}")
        finally:
            if cursor:
                cursor.close()
            if conn and conn.is_connected():
                conn.close()

    def log_action(self, action_type, description, conn=None):
        query = "INSERT INTO audit_logs (action_type, description) VALUES (%s, %s)"
        if conn:
            cursor = conn.cursor()
            cursor.execute(query, (action_type, description))
            cursor.close()
        else:
            self.execute_query(query, (action_type, description))