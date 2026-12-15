"""Run once per deployment, before starting either unprivileged service."""

import json
import os
import secrets
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from backend.db import engine


def provision():
    api = Path("/api_keys/config")
    tool = Path("/tool_keys/config")
    if not api.exists() or not tool.exists():
        delegation = secrets.token_hex(32)
        for file in (api, tool):
            config = dict(password=secrets.token_hex(32), delegation=delegation)
            if file == api:
                config["signing"] = secrets.token_hex(32)
            file.write_text(json.dumps(config))
    with engine.begin() as conn:
        for role, file in (("api", api), ("tool", tool)):
            os.chown(file, 10001, 10001)
            file.chmod(0o400)
            password = json.loads(file.read_text())["password"]
            # Identifiers are fixed above and values restricted to generated hex.
            if len(password) != 64 or bytes.fromhex(password).hex() != password:
                raise ValueError("Invalid role credential")
            conn.exec_driver_sql(f"ALTER ROLE {role} PASSWORD '{password}'")


def seed():
    with engine.begin() as conn:
        conn.execute(
            text("""
INSERT INTO departments VALUES (1,'Engineering'),(2,'Human Resources'),(3,'Operations') ON CONFLICT DO NOTHING;
INSERT INTO employees VALUES ('E102','Alex Morgan',1),('E103','Priya Shah',2),('E104','Jordan Lee',3) ON CONFLICT DO NOTHING;
INSERT INTO leave_balances SELECT id,20,10 FROM employees ON CONFLICT DO NOTHING;
INSERT INTO leave_transactions VALUES
(1,'E102','Annual','2026-03-02','2026-03-06',5,'Approved'),
(2,'E102','Sick','2026-05-11','2026-05-12',2,'Approved'),
(3,'E102','Annual','2026-09-14','2026-09-16',3,'Approved'),
(4,'E103','Sick','2026-04-03','2026-04-03',1,'Approved'),
(5,'E104','Annual','2026-10-05','2026-10-06',2,'Approved') ON CONFLICT DO NOTHING;
INSERT INTO support_tickets VALUES
(1048,'E102','VPN connection drops','The VPN disconnects after a few minutes on my home network.','IT','High','In progress',gen_random_uuid(),now()-interval '2 hours'),
(1045,'E102','Request for a new monitor','Please arrange a second display for my workstation.','IT','Normal','Open',gen_random_uuid(),now()-interval '1 day'),
(1042,'E102','Update payroll details','HR verified the change in the secure portal.','HR','Normal','Resolved',gen_random_uuid(),now()-interval '5 days'),
(1040,'E102','Email sync issue','Work email stopped syncing on my phone.','IT','Low','Resolved',gen_random_uuid(),now()-interval '9 days'),
(1041,'E103','Onboarding checklist','Please review the new hire checklist.','HR','Normal','Open',gen_random_uuid(),now()-interval '2 days')
ON CONFLICT DO NOTHING;
INSERT INTO ticket_events(ticket,event,created) SELECT id,'Ticket opened',created FROM support_tickets WHERE id<1100 ON CONFLICT DO NOTHING;
INSERT INTO ticket_events(ticket,event,created) SELECT id,status,created+interval '30 minutes' FROM support_tickets WHERE id<1100 AND status!='Open' ON CONFLICT DO NOTHING;
""")
        )


if __name__ == "__main__":
    command.upgrade(Config("alembic.ini"), "head")
    provision()
    seed()
    print("Schema and fixtures ready")
    from backend.rag.index import ingest

    print(ingest())
