import httpx
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
import os
import sys

from dotenv import load_dotenv

BASE = "https://cliprelayai.com/v1"


def key(name="CLIPRELAY_API_KEY"):
    if not os.getenv(name):
        raise ValueError(f"Set {name}")
    return os.environ[name]


def submit(path, body):
    response = httpx.post(BASE + path, headers={"Authorization": "Bearer " + key()},
                          json=body, timeout=180)
    response.raise_for_status()
    return response.json()


@tool
def image(prompt: str) -> dict:
    """Generate one square image."""
    return submit("/images/generations", {
        "model": "seedream-5.5", "prompt": prompt, "size": "1024x1024",
        "resolution": "1k", "n": 1,
    })


@tool
def video(prompt: str) -> dict:
    """Submit a five-second video job and return the receipt."""
    return submit("/video/generations", {
        "model": "seedance-2.5", "prompt": prompt, "duration": 5,
        "resolution": "480p", "aspect_ratio": "16:9",
    })


def plan(prompt):
    chat = ChatOpenAI(base_url=BASE, api_key=key(), model="deepseek-v4-pro",
                      max_retries=0, use_responses_api=False)
    return chat.bind_tools([image, video]).invoke(prompt)


if __name__ == "__main__":
    load_dotenv(".env")
    prompt = "A sailboat at sunrise"
    if "--image" in sys.argv:
        print(image.invoke({"prompt": prompt}))
    elif "--video" in sys.argv:
        print(video.invoke({"prompt": prompt}))
    else:
        reply = plan("Suggest an image of " + prompt)
        print(reply.content, reply.tool_calls)
