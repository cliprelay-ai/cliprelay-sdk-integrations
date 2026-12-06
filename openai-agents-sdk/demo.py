import asyncio
import httpx
from agents import Agent, ModelSettings, OpenAIChatCompletionsModel, Runner, function_tool, set_tracing_disabled
from openai import AsyncOpenAI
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


@function_tool
def video(prompt: str) -> dict:
    """Submit a five-second video job and return the receipt."""
    return submit("/video/generations", {
        "model": "seedance-2.5", "prompt": prompt, "duration": 5,
        "resolution": "480p", "aspect_ratio": "16:9",
    })


async def run(enable_video=False):
    set_tracing_disabled(True)
    async with AsyncOpenAI(base_url=BASE, api_key=key(), max_retries=0) as client:
        agent = Agent(
            name="Director",
            model=OpenAIChatCompletionsModel(model="gpt-6.2-sol", openai_client=client),
            tools=[video] if enable_video else [],
            model_settings=ModelSettings(parallel_tool_calls=False) if enable_video else ModelSettings(),
            tool_use_behavior="stop_on_first_tool",
        )
        prompt = ("Use video to make" if enable_video else "Describe") + " a sailboat at sunrise."
        result = await Runner.run(agent, prompt, max_turns=1)
        return result.final_output


if __name__ == "__main__":
    load_dotenv(".env")
    print(asyncio.run(run("--video" in sys.argv)))
