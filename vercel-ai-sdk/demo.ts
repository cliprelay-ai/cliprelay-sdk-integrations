import { createOpenAICompatible } from '@ai-sdk/openai-compatible'
import { createAnthropic } from '@ai-sdk/anthropic'
import { streamText, stepCountIs, tool } from 'ai'
import { z } from 'zod'

export function run(claude = false) {
  const apiKey = process.env.CLIPRELAY_API_KEY
  if (!apiKey) throw new Error('Set CLIPRELAY_API_KEY')
  const options = { apiKey, baseURL: 'https://cliprelayai.com/v1' }
  const model = claude
    ? createAnthropic(options)('claude-sonnet-5-5')
    : createOpenAICompatible({ ...options, name: 'cliprelay' })('gpt-6.2-sol')
  return streamText({
    model, maxRetries: 0, maxOutputTokens: 1024,
    prompt: 'Use double to double 21 and report the result.',
    stopWhen: stepCountIs(2),
    tools: {
      double: tool({
        description: 'Multiply a number by two',
        inputSchema: z.object({ n: z.number() }),
        execute: async ({ n }) => n * 2,
      }),
    },
  })
}

if (import.meta.main) {
  for await (const event of run(process.argv.includes('--claude')).fullStream) {
    if (event.type === 'error') throw event.error
    if (event.type === 'text-delta') process.stdout.write(event.text)
  }
  console.log()
}
