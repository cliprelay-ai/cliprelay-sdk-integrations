import os
import sys

from dotenv import load_dotenv

BASE = "https://cliprelayai.com/v1"


def key(name="CLIPRELAY_API_KEY"):
    if not os.getenv(name):
        raise ValueError(f"Set {name}")
    return os.environ[name]


def router(hybrid=False):
    os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
    from litellm import Router

    routes = []
    for model in ("claude-sonnet-5-5", "gpt-6.2-sol"):
        direct = hybrid and model == "gpt-6.2-sol"
        routes.append({
            "model_name": model,
            "litellm_params": {
                "model": "openai/" + model,
                "api_base": "https://api.openai.com/v1" if direct else BASE,
                "api_key": key("OPENAI_API_KEY") if direct else key(),
                "max_retries": 0,
            },
        })
    return Router(model_list=routes, num_retries=0)


def answer(routes, model):
    result = routes.completion(model=model, messages=[{"role": "user", "content": "Say hello."}])
    return result.choices[0].message.content


if __name__ == "__main__":
    load_dotenv(".env")
    model = "gpt-6.2-sol" if "--gpt" in sys.argv else "claude-sonnet-5-5"
    print(answer(router("--hybrid" in sys.argv), model))
