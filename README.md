# ClipRelay AI SDK integrations

Stream a tool call, plan a media job, or route chat by model. Each example runs independently. Start with the [offline suite](#offline-tests) to inspect the requests without an account or charges.

[API docs](https://cliprelayai.com/docs) · [Savings calculator](https://cliprelayai.com/calculator) · [Current pricing](https://cliprelayai.com/pricing)

## Switch an existing OpenAI client in two lines

With `os` and `OpenAI` imported and your ClipRelay key exported:

```python
client = OpenAI(base_url="https://cliprelayai.com/v1", api_key=os.environ["CLIPRELAY_API_KEY"])
reply = client.chat.completions.create(model="gpt-6.2-sol", messages=[{"role": "user", "content": "Hello"}])
```

Use the same base URL with the Vercel Anthropic provider. It appends `/messages` and sets `x-api-key` and `anthropic-version`. Chat Completions and media use Bearer authorization. Keep keys server-side.

## Choose a template

| Framework | Directory | Default run | Optional flags |
|---|---|---|---|
| Vercel AI SDK | [TypeScript](vercel-ai-sdk/) | GPT streams a reply and can call a local doubling tool | `--claude` uses native Messages |
| LangChain | [Python](langchain-python/) | DeepSeek returns text or proposed tool calls | `--image` or `--video` invokes one tool directly |
| LangChain | [JS / TypeScript](langchain-js/) | Same planning and tools as Python | `--image` or `--video` |
| LiteLLM Router | [Python](litellm/) | Claude via ClipRelay Chat Completions | `--gpt`, `--hybrid` or both |
| OpenAI Agents SDK | [Python](openai-agents-sdk/) | GPT via Chat Completions, tracing disabled | `--video` lets the agent submit a job and return its receipt |

## Offline tests

Use Python 3.12 and Node.js 24.12+ (native TypeScript support). Dependency installation requires internet. The tests use dummy credentials, mock the SDK HTTP transports and block external connections. No `.env` is needed.

From the repository root, in a fresh virtual environment:

```sh
python -m pip install -r requirements-test.txt
python -m compileall -q langchain-python litellm openai-agents-sdk test_contracts.py
python -m pytest -q
npm ci --prefix vercel-ai-sdk
npm run check --prefix vercel-ai-sdk
npm test --prefix vercel-ai-sdk
npm ci --prefix langchain-js
npm run check --prefix langchain-js
npm test --prefix langchain-js
```

The contracts check URLs, HTTP methods, credentials, model IDs and JSON bodies. They simulate streamed tool results on both Vercel protocols, media receipts, agent tool execution and both routing modes. They cannot verify live model availability, output quality or billing.

## Run a live example

**Live commands incur charges.** Enter one template directory, copy `.env.example` to `.env` and fill in `CLIPRELAY_API_KEY`. Existing shell variables take precedence.

| Runtime | Install inside the directory | Run | Example with a flag |
|---|---|---|---|
| Node | `npm ci` | `npm start` | `npm start -- --claude` in Vercel |
| Python | `python -m pip install -r requirements.txt` | `python demo.py` | `python demo.py --image` in LangChain |

Vercel can make two chat requests to complete a tool round trip. LangChain planning never executes media calls automatically. The media flags use the sample prompt in `demo.py` or `demo.ts`. Agents exposes its video tool only with explicit opt-in.

### Video jobs

Keep the returned job `id`. With the key exported in your shell, check the job every few seconds:

```sh
curl -fsS "https://cliprelayai.com/v1/video/generations/$JOB_ID" \
  -H "Authorization: Bearer $CLIPRELAY_API_KEY"
```

On `completed` or `succeeded`, read `video_url` or `url`. Stop on `failed`. If submission times out, check your request history before resubmitting to avoid duplicate charges.

### Hybrid routing

By default both configured models use ClipRelay. With `--hybrid`, Claude stays on ClipRelay and GPT uses OpenAI directly. Set `OPENAI_API_KEY` as well and ensure your OpenAI account has access to the selected model. Run `python demo.py --hybrid --gpt` to exercise the direct route. Add other direct models as explicit deployments with their own credentials. There is no automatic cross-provider fallback.

## Savings reference

USD snapshot on 2026-12-07 from the [public catalog](https://cliprelayai.com/v1/cliprelay-pricing). Reference prices are the comparison rates listed by ClipRelay. Text rows use 1 million uncached input tokens **plus** 1 million output tokens. Media rows use the example settings.

| Model | Workload | Reference | ClipRelay | Savings |
|---|---|---:|---:|---:|
| `claude-sonnet-5-5` | Text | $12.00 | $4.20 | 65% |
| `gpt-6.2-sol` | Text | $12.00 | $3.00 | 75% |
| `deepseek-v4-pro` | Text | $2.64 | $1.584 | 40% |
| `seedance-2.5` | 5 s, 480p, text to video | $0.514 | $0.430 | 16.3% |
| `seedream-5.5` | One 1K image | $0.020 | $0.009 | 55% |

Savings equal the price difference divided by the reference price. Media rows exclude planning calls. Rates, caching and usage can change your total. Check [pricing](https://cliprelayai.com/pricing) before running a batch.

[MIT License](LICENSE)
