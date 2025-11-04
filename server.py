#!/usr/bin/env python3
import os
import asyncio
from pathlib import Path
from fastmcp import FastMCP
from tweepy import Client

mcp = FastMCP("X MCP Server")

api_key = os.getenv("TWITTER_API_KEY", "")
api_secret = os.getenv("TWITTER_API_SECRET", "")
access_token = os.getenv("TWITTER_ACCESS_TOKEN", "")
access_token_secret = os.getenv("TWITTER_ACCESS_SECRET", "")

client = Client(
    consumer_key=api_key,
    consumer_secret=api_secret,
    access_token=access_token,
    access_token_secret=access_token_secret,
)

rate_limit_resets = {
    "home": 0,
    "tweet": 0,
    "reply": 0,
    "delete": 0,
}


async def with_rate_limit(endpoint: str, fn):
    """Handle rate limiting for API calls."""
    now = asyncio.get_event_loop().time() * 1000
    reset_time = rate_limit_resets[endpoint]

    if now < reset_time:
        wait_time = (reset_time - now) / 1000 + 1
        await asyncio.sleep(wait_time)

    try:
        result = await fn() if asyncio.iscoroutinefunction(fn) else fn()
        rate_limit_resets[endpoint] = now + (15 * 60 * 1000)
        return result
    except Exception as error:
        if getattr(error, "code", None) == 429:
            rate_limit_resets[endpoint] = now + (15 * 60 * 1000)
            raise Exception(f"Rate limit exceeded for {endpoint}. Please try again in 15 minutes.")
        raise


@mcp.tool()
async def get_home_timeline(limit: int = 20) -> str:
    """Get the most recent tweets from your home timeline.

    Args:
        limit: Number of tweets to retrieve (max 100)
    """
    limit = min(limit, 5)

    def fetch():
        return client.get_users_mentions(
            id=1,
            max_results=limit,
            tweet_fields=["author_id", "created_at"],
            expansions=["author_id"],
        )

    timeline = await with_rate_limit("home", fetch)
    return str(timeline)


@mcp.tool()
async def create_tweet(text: str, image_path: str = None, video_path: str = None) -> str:
    """Create a new tweet with optional image or video attachment.

    Args:
        text: The text content of the tweet (max 280 characters)
        image_path: Optional absolute path to an image file (PNG, JPEG, GIF, WEBP)
        video_path: Optional absolute path to a video file (MP4, MOV, AVI, WEBM, M4V)
    """
    if image_path and video_path:
        raise ValueError("Cannot attach both image and video to the same tweet.")

    media_id = None

    if image_path:
        try:
            media_path = Path(image_path).resolve()
            if not media_path.is_file():
                raise FileNotFoundError(f"File not found: {media_path.name}")

            file_size = media_path.stat().st_size
            if file_size > 5 * 1024 * 1024:
                raise ValueError(f"File size exceeds 5MB limit ({file_size / 1024 / 1024:.2f}MB)")

            supported = ["png", "jpg", "jpeg", "gif", "webp"]
            if media_path.suffix.lower()[1:] not in supported:
                raise ValueError(f"Unsupported image format. Supported: {', '.join(supported)}")

            media = client.upload_media(filename=str(media_path))
            media_id = media.data["media_id"]
        except Exception as error:
            raise Exception(f"Failed to upload image: {str(error)}")

    if video_path:
        try:
            media_path = Path(video_path).resolve()
            if not media_path.is_file():
                raise FileNotFoundError(f"File not found: {media_path.name}")

            file_size = media_path.stat().st_size
            if file_size > 512 * 1024 * 1024:
                raise ValueError(f"Video size exceeds 512MB limit ({file_size / 1024 / 1024:.2f}MB)")

            supported = ["mp4", "mov", "avi", "webm", "m4v"]
            if media_path.suffix.lower()[1:] not in supported:
                raise ValueError(f"Unsupported video format. Supported: {', '.join(supported)}")

            media = client.upload_media(filename=str(media_path), media_category="tweet_video")
            media_id = media.data["media_id"]
        except Exception as error:
            raise Exception(f"Failed to upload video: {str(error)}")

    def create():
        if media_id:
            return client.create_tweet(text=text, media_ids=[media_id])
        return client.create_tweet(text=text)

    tweet = await with_rate_limit("tweet", create)
    return str(tweet)


@mcp.tool()
async def reply_to_tweet(
    tweet_id: str, text: str, image_path: str = None, video_path: str = None
) -> str:
    """Reply to a tweet with optional image or video attachment.

    Args:
        tweet_id: The ID of the tweet to reply to
        text: The text content of the reply (max 280 characters)
        image_path: Optional absolute path to an image file
        video_path: Optional absolute path to a video file
    """
    if image_path and video_path:
        raise ValueError("Cannot attach both image and video to the same reply.")

    media_id = None

    if image_path:
        try:
            media_path = Path(image_path).resolve()
            if not media_path.is_file():
                raise FileNotFoundError(f"File not found: {media_path.name}")

            file_size = media_path.stat().st_size
            if file_size > 5 * 1024 * 1024:
                raise ValueError(f"File size exceeds 5MB limit ({file_size / 1024 / 1024:.2f}MB)")

            supported = ["png", "jpg", "jpeg", "gif", "webp"]
            if media_path.suffix.lower()[1:] not in supported:
                raise ValueError(f"Unsupported image format. Supported: {', '.join(supported)}")

            media = client.upload_media(filename=str(media_path))
            media_id = media.data["media_id"]
        except Exception as error:
            raise Exception(f"Failed to upload image: {str(error)}")

    if video_path:
        try:
            media_path = Path(video_path).resolve()
            if not media_path.is_file():
                raise FileNotFoundError(f"File not found: {media_path.name}")

            file_size = media_path.stat().st_size
            if file_size > 512 * 1024 * 1024:
                raise ValueError(f"Video size exceeds 512MB limit ({file_size / 1024 / 1024:.2f}MB)")

            supported = ["mp4", "mov", "avi", "webm", "m4v"]
            if media_path.suffix.lower()[1:] not in supported:
                raise ValueError(f"Unsupported video format. Supported: {', '.join(supported)}")

            media = client.upload_media(filename=str(media_path), media_category="tweet_video")
            media_id = media.data["media_id"]
        except Exception as error:
            raise Exception(f"Failed to upload video: {str(error)}")

    def reply():
        if media_id:
            return client.create_tweet(
                text=text, in_reply_to_tweet_id=tweet_id, media_ids=[media_id]
            )
        return client.create_tweet(text=text, in_reply_to_tweet_id=tweet_id)

    reply_tweet = await with_rate_limit("reply", reply)
    return str(reply_tweet)


@mcp.tool()
async def delete_tweet(tweet_id: str) -> str:
    """Delete one of your tweets.

    Args:
        tweet_id: The ID of the tweet to delete
    """

    def delete():
        return client.delete_tweet(id=tweet_id)

    deleted = await with_rate_limit("delete", delete)
    return str(deleted)


if __name__ == "__main__":
    mcp.run()
