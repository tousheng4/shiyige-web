"""数据库初始化脚本：运行所有待执行的 Alembic 迁移"""
import subprocess
import sys


def main() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        capture_output=False,
    )
    sys.exit(result.returncode)


if __name__ == "__main__":
    main()
