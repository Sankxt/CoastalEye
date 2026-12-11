import asyncio
import os

from dotenv import load_dotenv
from atproto import AsyncClient


# Load variables from main_backend/.env
load_dotenv()


BLUESKY_HANDLE = os.getenv("BLUESKY_HANDLE")
BLUESKY_APP_PASSWORD = os.getenv("BLUESKY_APP_PASSWORD")


async def main():
    # Check environment variables
    if not BLUESKY_HANDLE:
        raise ValueError(
            "BLUESKY_HANDLE is missing from .env"
        )

    if not BLUESKY_APP_PASSWORD:
        raise ValueError(
            "BLUESKY_APP_PASSWORD is missing from .env"
        )

    # Create Bluesky client
    client = AsyncClient()

    print("======================================")
    print("      COASTALEYE BLUESKY TEST")
    print("======================================")

    print("\nLogging into Bluesky...")

    try:
        await client.login(
            BLUESKY_HANDLE,
            BLUESKY_APP_PASSWORD,
        )
        print("Bluesky login successful.")

        response = await client.app.bsky.feed.search_posts(
            params={
                "q": "cyclone",
                "limit": 5,
            }
        )
        print("Bluesky search completed; posts returned:", len(response.posts))
    finally:
        await client.request.close()


if __name__ == "__main__":
    asyncio.run(main())