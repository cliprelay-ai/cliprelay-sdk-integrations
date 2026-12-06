import { ChatOpenAI } from '@langchain/openai'
import { tool } from '@langchain/core/tools'
import { z } from 'zod'

const baseURL = 'https://cliprelayai.com/v1'
function key() {
  const value = process.env.CLIPRELAY_API_KEY
  if (!value) throw new Error('Set CLIPRELAY_API_KEY')
  return value
}

async function submit(path: string, body: object) {
  const res = await fetch(baseURL + path, {
    method: 'POST', redirect: 'error', signal: AbortSignal.timeout(180000),
    headers: { Authorization: 'Bearer ' + key(), 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error('Media submission returned HTTP ' + res.status)
  return await res.json()
}

const schema = z.object({ prompt: z.string().min(1) })
export const image = tool(({ prompt }) => submit('/images/generations', {
  model: 'seedream-5.5', prompt, size: '1024x1024', resolution: '1k', n: 1,
}), { name: 'image', description: 'Create one square image', schema })

export const video = tool(({ prompt }) => submit('/video/generations', {
  model: 'seedance-2.5', prompt, duration: 5, resolution: '480p', aspect_ratio: '16:9',
}), { name: 'video', description: 'Submit a five-second video job', schema })

export function plan(prompt: string) {
  return new ChatOpenAI({
    model: 'deepseek-v4-pro', apiKey: key(), configuration: { baseURL }, maxRetries: 0,
  }).bindTools([image, video]).invoke(prompt)
}

if (import.meta.main) {
  const prompt = 'A sailboat at sunrise'
  const mode = process.argv[2]
  if (mode === '--image') console.log(await image.invoke({ prompt }))
  else if (mode === '--video') console.log(await video.invoke({ prompt }))
  else {
    const reply = await plan('Suggest an image of ' + prompt)
    console.log(reply.content, reply.tool_calls)
  }
}
