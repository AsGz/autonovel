#!/usr/bin/env python3
"""Compatibility notice for the legacy batch-drafting experiment."""


def main():
    print(
        "run_drafts.py 已迁移到 scripts/experimental/run_drafts.py。\n"
        "它仍保留旧的实验逻辑，不属于当前主流水线；建议优先使用 run_pipeline.py --phase drafting。"
    )


if __name__ == "__main__":
    main()
