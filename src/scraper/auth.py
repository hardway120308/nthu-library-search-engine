"""Create a Playwright storage state after an interactive library login."""

import argparse
import asyncio
from pathlib import Path

from scraper.client import WebClient

SEARCH_URL = (
    "https://nthu.primo.exlibrisgroup.com/discovery/search?"
    "query=any,contains,1&tab=Everything&search_scope=MyInst_and_CI_NoResearch"
    "&vid=886UST_NTHU:886UST_NTHU&lang=zh-tw"
)


async def create_storage_state(output_path: Path) -> None:
    """Open a visible browser and save the state after the user logs in."""
    client = WebClient(headless=False, storage_state_path=None)
    try:
        await client.goto(SEARCH_URL)
        print("請在開啟的瀏覽器中完成 NTHU 登入。")
        await asyncio.to_thread(input, "確認已登入並看到圖書館頁面後按 Enter...")
        await client.save_storage_state(output_path)
    finally:
        await client.close()
    print(f"登入狀態已儲存至 {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(".auth/nthu-storage-state.json"),
        help="Path for the private Playwright storage-state file",
    )
    args = parser.parse_args()
    asyncio.run(create_storage_state(args.output))


if __name__ == "__main__":
    main()
