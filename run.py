# -*- coding: utf-8 -*-
"""双击运行入口（开发态）。打包后由 PyInstaller 生成的 exe 代替。

设置环境变量 XNWZ_SELFTEST=1 可执行一次无界面自检（用于验证打包产物）。
"""

import os
import sys


def main() -> None:
    if os.environ.get("XNWZ_SELFTEST") == "1":
        from app.selftest import run

        sys.exit(run())

    from app.main import main as run_app

    run_app()


if __name__ == "__main__":
    main()
