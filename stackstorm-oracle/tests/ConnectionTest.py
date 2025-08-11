import cx_Oracle

# Update these values to match your environment
username = "HRUSER"
password = "xxxxxxxxxxxxxxx"
hostname = "172.16.230.130"
port = 1521
#service_name = "ORCLCDB"
service_name = "ORCLPDB1"

try:
    dsn = cx_Oracle.makedsn(hostname, port, service_name=service_name)
    conn = cx_Oracle.connect(user=username, password=password, dsn=dsn)

    print("✅ Connection successful.")
    print("Database Version :", conn.version)

    conn.close()

except Exception as e:
    print("❌ Failed to connect.")
    print("Error :", e)
