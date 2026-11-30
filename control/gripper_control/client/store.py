# 与数据库交互（夹爪）
# gripper_control/client/store.py
#
# 取自 Data_Function/ABB/Client/Store.py 中与夹爪有关的部分；机器人表已去掉，逻辑未改。
# 改动：MySQL 连接参数改为从环境变量读取，密码不再写在源码里。
#
# 三种后端，由 config.RUNTIME_CONFIG["DB_URL"] 选择：
#   "memory"                    内存列表，调试用
#   "sqlite:///gripper.db"      单文件 sqlite，默认
#   "mysql"                     kuka_cell 库的 ABB_gripper 表（建表语句见 README）

import json
import os
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from .objects import GripperState

MYSQL_CFG = {
    "host": os.getenv("GRIPPER_MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("GRIPPER_MYSQL_PORT", "3306")),
    "user": os.getenv("GRIPPER_MYSQL_USER", "root"),
    "password": os.getenv("GRIPPER_MYSQL_PASSWORD", ""),
    "database": os.getenv("GRIPPER_MYSQL_DB", "kuka_cell"),
    "charset": "utf8mb4",
}

GRIPPER_INSERT_SQL = """
    INSERT INTO `ABB_gripper`
      (ts, position, velocity, force, voltage, temperature,
       torque_enabled, operating_mode, is_gripping, hardware_error)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
"""

_GRIPPER_COLS = ("ts,position,velocity,force,voltage,temperature,"
                 "torque_enabled,operating_mode,is_gripping,hardware_error")


def _gripper_row(s: GripperState) -> Tuple:
    return (
        float(s.timestamp),
        int(s.position), int(s.velocity), int(s.force),
        float(s.voltage), int(s.temperature),
        int(bool(s.torque_enabled)), int(s.operating_mode),
        int(bool(s.is_gripping)), int(s.hardware_error),
    )


class Store:
    """统一入口。夹爪状态写 gripper 表，事件走 events 表。"""

    def __init__(self, url: str = "memory"):
        self.url = url
        self.memory: List[Tuple[str, Any]] = []
        self.conn: Optional[sqlite3.Connection] = None
        self.mysql = url == "mysql"

        if url.startswith("sqlite:///"):
            path = url.replace("sqlite:///", "", 1)
            self.conn = sqlite3.connect(path)
            self._init_sqlite()

    # ---------- sqlite ----------
    def _init_sqlite(self):
        assert self.conn is not None
        cur = self.conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS gripper(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              ts REAL, position INTEGER, velocity INTEGER, force INTEGER,
              voltage REAL, temperature INTEGER,
              torque_enabled INTEGER, operating_mode INTEGER,
              is_gripping INTEGER, hardware_error INTEGER,
              receive_ts DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS events(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              kind TEXT NOT NULL,
              payload TEXT NOT NULL,
              ts DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.conn.commit()

    # ---------- mysql ----------
    def _mysql_conn(self):
        import mysql.connector
        return mysql.connector.connect(**MYSQL_CFG)

    # ---------- 写入 ----------
    def save_gripper_state(self, state: GripperState):
        if self.conn:
            cur = self.conn.cursor()
            cur.execute(
                f"INSERT INTO gripper({_GRIPPER_COLS}) VALUES(" + ",".join(["?"] * 10) + ")",
                _gripper_row(state),
            )
            self.conn.commit()
        elif self.mysql:
            self.bulk_save_gripper([state])
        else:
            self.memory.append(("gripper", state.as_dict()))

    def save_event(self, kind: str, payload: Any):
        text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
        if self.conn:
            cur = self.conn.cursor()
            cur.execute("INSERT INTO events(kind, payload) VALUES(?, ?)", (kind, text))
            self.conn.commit()
        else:
            self.memory.append((kind, text))

    # ---------- 批量写入（退出时一次性落库）----------
    def bulk_save_gripper(self, rows: List[GripperState], chunk_size: int = 1000) -> int:
        data = [_gripper_row(r) for r in rows]
        if not data:
            return 0

        if self.conn:
            cur = self.conn.cursor()
            cur.executemany(
                f"INSERT INTO gripper({_GRIPPER_COLS}) VALUES(" + ",".join(["?"] * 10) + ")", data)
            self.conn.commit()
            return len(data)

        if self.mysql:
            conn = self._mysql_conn()
            total = 0
            try:
                conn.start_transaction()
                cur = conn.cursor()
                for i in range(0, len(data), chunk_size):
                    batch = data[i:i + chunk_size]
                    cur.executemany(GRIPPER_INSERT_SQL, batch)
                    total += len(batch)
                conn.commit()
                cur.close()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
            return total

        self.memory.extend(("gripper", r.as_dict()) for r in rows)
        return len(rows)

    # ---------- 读取 ----------
    def list_events(self) -> List[Tuple[str, str]]:
        if self.conn:
            cur = self.conn.cursor()
            cur.execute("SELECT kind, payload FROM events ORDER BY id DESC")
            return cur.fetchall()
        return [(k, v) for k, v in self.memory if k != "gripper"]

    def dump(self) -> List[Dict[str, Any]]:
        return [{"kind": k, "payload": v} for k, v in self.memory]

    def close(self):
        if self.conn:
            self.conn.close()
            self.conn = None
