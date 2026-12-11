from django.db import connection
c = connection.cursor()
c.execute("SHOW TABLES")
print("mysql> SHOW TABLES;")
for r in c.fetchall():
    print("| " + r[0])
print()
for t in ("enterprise", "risk_metric"):
    c.execute("SHOW CREATE TABLE " + t)
    print(f"mysql> SHOW CREATE TABLE {t};")
    print(c.fetchone()[1])
    print()
c.execute("SELECT e.ent_name, m.metric_date, m.score_total, m.credit_level FROM enterprise e JOIN risk_metric m USING(credit_code) ORDER BY m.score_total DESC")
print("mysql> SELECT e.ent_name, m.metric_date, m.score_total, m.credit_level FROM enterprise e JOIN risk_metric m USING(credit_code);")
for row in c.fetchall():
    print(" | ".join(str(x) for x in row))
