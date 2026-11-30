"""测试全局隔离：强制使用独立 SQLite 测试库，避免污染生产 PG 库。

必须在任何 api.* 模块被导入之前设置环境变量——api.config 在模块加载时
读取 DATABASE_URL，且 load_dotenv 默认 override=False，因此这里设置的值
不会被 .env 里的生产连接串覆盖。这样 pytest 全部走 data/wall_test.db，
而运行中的后端（e2e / 本地直跑）仍读 .env 走 PostgreSQL。
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{ROOT / 'data' / 'wall_test.db'}"
