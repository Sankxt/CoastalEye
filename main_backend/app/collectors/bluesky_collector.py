import os
from datetime import datetime
from typing import Any, Dict, List, Optional

from atproto import AsyncClient
from dotenv import load_dotenv


# Load backend .env
load_dotenv()


BLUESKY_HANDLE = os.getenv("BLUESKY_HANDLE")
BLUESKY_APP_PASSWORD = os.getenv("BLUESKY_APP_PASSWORD")


class BlueskyCollector:
    """
    Authenticated Bluesky collector for CoastalEye.

    This collector only collects public Bluesky posts.
    It does not access direct messages.
    """

    def __init__(self):
        self.handle = BLUESKY_HANDLE
        self.app_password = BLUESKY_APP_PASSWORD

        self.client = AsyncClient()
        self.logged_in = False

    async def login(self):
        """
        Login to Bluesky using the App Password.
        """

        if not self.handle:
            raise ValueError(
                "BLUESKY_HANDLE is missing from .env"
            )

        if not self.app_password:
            raise ValueError(
                "BLUESKY_APP_PASSWORD is missing from .env"
            )

        if not self.logged_in:

            await self.client.login(
                self.handle,
                self.app_password,
            )

            self.logged_in = True

    async def search_posts(
        self,
        query: str,
        limit: int = 25,
    ) -> List[Dict[str, Any]]:
        """
        Search public Bluesky posts.

        Args:
            query:
                Search keyword, for example:
                cyclone, flood, storm surge

            limit:
                Maximum number of posts.

        Returns:
            Normalized Bluesky posts.
        """

        if not query or not query.strip():
            raise ValueError(
                "Bluesky search query cannot be empty."
            )

        limit = max(1, min(limit, 100))

        # Make sure we're authenticated
        await self.login()

        # Search Bluesky
        response = await self.client.app.bsky.feed.search_posts(
            params={
                "q": query.strip(),
                "limit": limit,
            }
        )

        return [
            self._normalize_post(post)
            for post in response.posts
        ]

    def _normalize_post(
        self,
        post: Any,
    ) -> Dict[str, Any]:
        """
        Convert Bluesky SDK post into the structure
        required by CoastalEye.
        """

        content = post.record.text

        created_at = post.record.created_at

        post_timestamp: Optional[datetime] = None

        if created_at:

            try:
                post_timestamp = datetime.fromisoformat(
                    created_at.replace(
                        "Z",
                        "+00:00",
                    )
                )

            except ValueError:
                post_timestamp = None

        author_handle = None

        if post.author:
            author_handle = post.author.handle

        return {
            "platform": "Bluesky",

            "post_id": post.uri or "",

            "author": author_handle,

            "content": content,

            "post_timestamp": post_timestamp,

            # Additional Bluesky identifiers
            "uri": post.uri,

            "cid": post.cid,
        }