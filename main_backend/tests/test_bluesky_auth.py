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

    # Login using App Password
    profile = await client.login(
        BLUESKY_HANDLE,
        BLUESKY_APP_PASSWORD,
    )

    print("Login successful!")
    print("Handle:", profile.handle)
    print("DID:", profile.did)

    # Search public posts
    print("\nSearching for cyclone posts...")

    response = await client.app.bsky.feed.search_posts(
        params={
            "q": "cyclone",
            "limit": 5,
        }
    )

    print("Posts found:", len(response.posts))

    # Display posts
    for index, post in enumerate(response.posts, start=1):

        print("\n--------------------------------------")
        print(f"POST {index}")
        print("--------------------------------------")

        print("Author:", post.author.handle)
        print("Text:", post.record.text)
        print("URI:", post.uri)
        print("CID:", post.cid)
        print("Created:", post.record.created_at)

    print("\n======================================")
    print("       BLUESKY TEST COMPLETED")
    print("======================================")


if __name__ == "__main__":
    asyncio.run(main())