import os
from datetime import datetime
from typing import Any, Dict, List, Optional
from urllib.parse import quote

from atproto import AsyncClient
from dotenv import load_dotenv


# Load backend .env
load_dotenv()


BLUESKY_HANDLE = os.getenv("BLUESKY_HANDLE")
BLUESKY_APP_PASSWORD = os.getenv("BLUESKY_APP_PASSWORD")


class BlueskyConfigurationError(RuntimeError):
    pass


class BlueskyResponseError(RuntimeError):
    pass


class BlueskyPostNotFound(RuntimeError):
    pass


def bluesky_post_url(post_id: str) -> Optional[str]:
    """Build a public Bluesky link from a validated AT Protocol post URI."""
    if not post_id.startswith("at://"):
        return None

    parts = post_id[5:].split("/")
    if (
        len(parts) != 3
        or not parts[0]
        or parts[1] != "app.bsky.feed.post"
        or not parts[2]
    ):
        return None

    profile_id = quote(parts[0], safe=":")
    record_key = quote(parts[2], safe="")
    return f"https://bsky.app/profile/{profile_id}/post/{record_key}"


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
            raise BlueskyConfigurationError(
                "BLUESKY_HANDLE is missing from .env"
            )

        if not self.app_password:
            raise BlueskyConfigurationError(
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

        limit = max(1, min(limit, 25))

        # Make sure we're authenticated
        await self.login()

        # Search Bluesky
        response = await self.client.app.bsky.feed.search_posts(
            params={
                "q": query.strip(),
                "limit": limit,
            }
        )

        posts = getattr(response, "posts", None)
        if not isinstance(posts, list):
            raise BlueskyResponseError(
                "Bluesky search response did not contain a post list."
            )

        return [
            self._normalize_post(post)
            for post in posts
        ]

    async def get_post(self, post_uri: str) -> Dict[str, Any]:
        """Fetch and normalize one public post by its AT Protocol URI."""
        if bluesky_post_url(post_uri) is None:
            raise BlueskyResponseError(
                "Post identifier is not a Bluesky post URI."
            )

        await self.login()
        response = await self.client.app.bsky.feed.get_posts(
            params={"uris": [post_uri]}
        )
        posts = getattr(response, "posts", None)
        if not isinstance(posts, list):
            raise BlueskyResponseError(
                "Bluesky post lookup response did not contain a post list."
            )

        post = next(
            (
                item for item in posts
                if getattr(item, "uri", None) == post_uri
            ),
            None,
        )
        if post is None:
            raise BlueskyPostNotFound(
                "Bluesky post is unavailable."
            )

        return self._normalize_post(post)

    async def close(self) -> None:
        await self.client.request.close()

    def _normalize_post(
        self,
        post: Any,
    ) -> Dict[str, Any]:
        """
        Convert Bluesky SDK post into the structure
        required by CoastalEye.
        """

        record = getattr(post, "record", None)
        content = getattr(record, "text", None)
        uri = getattr(post, "uri", None)
        author_handle = getattr(
            getattr(post, "author", None),
            "handle",
            None,
        )
        created_at = getattr(record, "created_at", None)

        if (
            not isinstance(content, str)
            or not content.strip()
            or not isinstance(uri, str)
            or bluesky_post_url(uri) is None
            or not isinstance(author_handle, str)
            or not author_handle.strip()
            or not isinstance(created_at, str)
        ):
            raise BlueskyResponseError(
                "Bluesky returned incomplete post data."
            )

        try:
            post_timestamp = datetime.fromisoformat(
                created_at.replace("Z", "+00:00")
            )
        except ValueError as exc:
            raise BlueskyResponseError(
                "Bluesky returned an invalid post timestamp."
            ) from exc

        if post_timestamp.tzinfo is None:
            raise BlueskyResponseError(
                "Bluesky returned a timezone-naive post timestamp."
            )

        return {
            "platform": "Bluesky",

            "post_id": uri,

            "author": author_handle,

            "content": content,

            "post_timestamp": post_timestamp,

            # Additional Bluesky identifiers
            "uri": uri,

            "cid": post.cid,
        }